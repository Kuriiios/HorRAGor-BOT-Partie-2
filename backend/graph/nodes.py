from typing import Any, Dict, List

from backend.services.llm_service import get_llm_service
from backend.tools.calculator_tools import calculate_movie_age
from backend.tools.faiss_router import search_film
from backend.tools.recommendation_tools import find_similar_horror_movies
from backend.tools.sql_tools import query_movie_metadata
from backend.tools.tool_registry import dispatch_tool
from backend.graph.judge_node import judge_response


def _build_movie_summary(movie: Dict[str, Any], similar_movies: List[Dict[str, Any]]) -> str:
    title = movie.get("title") or "Titre inconnu"
    director = movie.get("director") or movie.get("directors") or "inconnu"
    year = movie.get("release_year") or movie.get("year") or movie.get("release_date")
    genre = movie.get("genre") or movie.get("genres") or "inconnu"
    rating = movie.get("average_rating") or movie.get("rating") or movie.get("score")
    synopsis = movie.get("description") or movie.get("synopsis") or "Aucun synopsis disponible."

    lines = [
        f"Titre : {title}",
        f"Année : {year or 'inconnue'}",
        f"Âge du film : {calculate_movie_age(year) if isinstance(year, int) else 'indisponible'}",
        f"Réalisateur : {director}",
        f"Genre : {genre}",
        f"Note moyenne : {rating if rating is not None else 'non renseignée'}",
        "---",
        f"Synopsis : {synopsis}",
    ]

    if similar_movies:
        similar_titles = [m.get("title") or str(m.get("id")) for m in similar_movies][:3]
        lines.append("---")
        lines.append("Films similaires recommandés :")
        lines.extend([f"- {title}" for title in similar_titles])

    return "\n".join(lines)


def metadata_node(state: Dict[str, Any]) -> Dict[str, Any]:
    question = state["question"]
    movie_id = search_film(question)
    state["movie_id"] = movie_id

    if movie_id is None:
        state["response"] = "Film introuvable."
        state["detail"] = "Aucun film trouvé dans l'index rapide FAISS."
        state["success"] = False
        state["verdict"] = "rejected"
        return state

    movie = query_movie_metadata(movie_id)
    if not movie:
        state["response"] = "Film introuvable."
        state["detail"] = (
            "Référence film trouvée, mais aucune métadonnée disponible dans la base de données."
        )
        state["success"] = False
        state["verdict"] = "rejected"
        return state

    movie_genre = movie.get("genre") or movie.get("genres") or "inconnu"
    state["movie_title"] = movie.get("title")
    state["movie_year"] = movie.get("release_year") or movie.get("year") or movie.get("release_date")
    state["movie_director"] = movie.get("director") or movie.get("directors")
    state["movie_genre"] = movie_genre
    similar_movies = find_similar_horror_movies(movie_id, k=3) or []
    state["similar_movies"] = similar_movies
    state["response"] = _build_movie_summary(movie, similar_movies)
    state["detail"] = (
        "La réponse a été construite à partir des métadonnées du film et de recommandations similaires."
    )
    state["success"] = True
    state["verdict"] = "accepted"
    return state


def tool_dispatcher_node(state: Dict[str, Any]) -> Dict[str, Any]:
    question = (state.get("question") or "").strip()
    movie_id = state.get("movie_id")
    if not question or movie_id is None:
        state["detail"] = state.get(
            "detail",
            "Aucune action de tool-dispatcher n'a pu être déterminée."
        )
        return state

    tool_result = dispatch_tool(question, state)
    tool_name = tool_result.get("tool_name")
    tool_output = tool_result.get("tool_output")

    if tool_name and tool_output:
        state["response"] = f"{state.get('response', '')}\n\n{tool_output}"
        state["tool_action"] = tool_name
        state["tool_output"] = tool_output
        state["detail"] = f"Outil exécuté : {tool_name}."
    else:
        state["detail"] = state.get(
            "detail",
            "Aucune action de tool-dispatcher n'a été appliquée."
        )
    return state


def llm_node(state: Dict[str, Any]) -> Dict[str, Any]:
    question = state.get("question") or ""
    if not question or state.get("movie_id") is None:
        return state

    llm_service = get_llm_service()

    # En mode local (sans OpenAI), on conserve la réponse structurée pour éviter
    # les sorties bruitées (prompt leakage) des petits modèles de génération.
    if not getattr(llm_service, "use_openai", True):
        return state

    final_answer = llm_service.synthesize_response(question, state)
    if final_answer:
        state["response"] = final_answer
        state["detail"] = state.get(
            "detail",
            "Réponse finale enrichie par le moteur LLM."
        )
    return state


def judge_node(state: Dict[str, Any]) -> Dict[str, Any]:
    response = state.get("response", "")
    
    # Use the judge_response function for validation
    judgment = judge_response(response)
    
    state["success"] = judgment["success"]
    state["verdict"] = judgment["verdict"]
    state["detail"] = state.get("detail", judgment["reasoning"])
    
    return state