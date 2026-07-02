from typing import Any, Callable, Dict, List, Optional, TypedDict

from backend.services.llm_service import get_llm_service
from backend.tools.calculator_tools import calculate_movie_age
from backend.tools.recommendation_tools import find_similar_horror_movies
from backend.tools.scraping_tools import scrape_detailed_synopsis
from backend.tools.survival_tools import horror_survival_simulator
from backend.tools.sql_tools import query_movie_metadata


class ToolSpec(TypedDict):
    name: str
    description: str
    keywords: List[str]
    executor: Callable[[Dict[str, Any]], Optional[str]]


def _recommendation_tool(state: Dict[str, Any]) -> Optional[str]:
    movie_id = state.get("movie_id")
    if movie_id is None:
        return None

    similar_movies = state.get("similar_movies") or find_similar_horror_movies(movie_id, k=5)
    if not similar_movies:
        return "Aucune recommandation disponible pour ce film."

    titles = [m.get("title") or str(m.get("id")) for m in similar_movies][:5]
    return "Films similaires recommandés :\n" + "\n".join(f"- {title}" for title in titles)


def _age_tool(state: Dict[str, Any]) -> Optional[str]:
    movie_year = state.get("movie_year")
    if not isinstance(movie_year, int):
        movie_title = state.get("movie_title") or "ce film"
        return f"Je n'ai pas l'année de sortie de {movie_title}, donc je ne peux pas calculer son âge exact."
    age = calculate_movie_age(movie_year)
    return f"Ce film est sorti il y a {age} ans."


def _metadata_tool(state: Dict[str, Any]) -> Optional[str]:
    director = state.get("movie_director")
    genre = state.get("movie_genre")
    year = state.get("movie_year")
    if not director and not genre and not year:
        return None

    pieces = []
    if director:
        pieces.append(f"Réalisateur : {director}")
    if genre:
        pieces.append(f"Genre : {genre}")
    if isinstance(year, int):
        pieces.append(f"Année de sortie : {year}")
    return "Informations sur le film : " + "; ".join(pieces) if pieces else None


def _synopsis_tool(state: Dict[str, Any]) -> Optional[str]:
    title = state.get("movie_title")
    response = state.get("response", "")
    if not title or not response:
        return None

    synopsis_parts = response.split("---")
    for part in synopsis_parts:
        if "Synopsis" in part or "synopsis" in part:
            return part.strip()
    
    return None


def _scraping_tool(state: Dict[str, Any]) -> Optional[str]:
    """
    Outil de scraping pour obtenir des informations détaillées depuis le web.
    """
    movie_title = state.get("movie_title")
    if not movie_title:
        return None
    
    try:
        synopsis = scrape_detailed_synopsis(movie_title)
        if synopsis:
            return f"📖 Informations détaillées sur {movie_title}:\n\n{synopsis}"
        return None
    except Exception as e:
        print(f"Erreur scraping: {e}")
        return None


def _survival_simulator_tool(state: Dict[str, Any]) -> Optional[str]:
    """
    Outil de simulation de survie dans l'univers horrifique du film.
    """
    movie_title = state.get("movie_title")
    movie_year = state.get("movie_year")
    movie_genre = state.get("movie_genre")
    
    if not movie_title:
        return None
    
    try:
        result = horror_survival_simulator(
            movie_title=movie_title,
            movie_year=movie_year,
            movie_genre=movie_genre,
            synopsis=state.get("response", "")
        )
        return result.get("analysis")
    except Exception as e:
        print(f"Erreur simulation: {e}")
        return None


TOOL_REGISTRY: List[ToolSpec] = [
    {
        "name": "recommendation_tool",
        "description": "Fournit des films similaires basés sur l'index de recommandations.",
        "keywords": ["similaire", "recommande", "recommandation", "film comme", "films comme", "semblable", "suggestion", "conseille", "conseil"],
        "executor": _recommendation_tool,
    },
    {
        "name": "age_tool",
        "description": "Calcule l'âge du film en années.",
        "keywords": ["âge", "ancien", "année", "sorti", "date de sortie", "quand"],
        "executor": _age_tool,
    },
    {
        "name": "metadata_tool",
        "description": "Expose des faits rapides sur le film (genre, réalisateur, année).",
        "keywords": ["réalisateur", "genre", "note", "classement", "information", "détail", "qui a réalisé"],
        "executor": _metadata_tool,
    },
    {
        "name": "synopsis_tool",
        "description": "Propose un synopsis synthétique du film en se basant sur les métadonnées existantes.",
        "keywords": ["synopsis", "résumé", "histoire", "intrigue", "c'est quoi"],
        "executor": _synopsis_tool,
    },
    {
        "name": "scraping_tool",
        "description": "Scrape le web pour obtenir des informations détaillées et anecdotes sur le film.",
        "keywords": ["détail", "anecdote", "trivia", "info supplémentaire", "en savoir plus", "plus de détails", "web"],
        "executor": _scraping_tool,
    },
    {
        "name": "survival_simulator_tool",
        "description": "Simule les chances de survie de l'utilisateur dans l'univers horrifique du film.",
        "keywords": ["survie", "survivre", "chance", "moi", "je", "et moi", "si j'étais", "survivrais"],
        "executor": _survival_simulator_tool,
    },
]


def _keyword_choose_tool(question: str, state: Dict[str, Any]) -> Optional[ToolSpec]:
    normalized = question.lower().strip()
    for tool in TOOL_REGISTRY:
        if any(keyword in normalized for keyword in tool["keywords"]):
            return tool
    return None


def choose_tool(question: str, state: Dict[str, Any]) -> Optional[ToolSpec]:
    llm_service = get_llm_service()
    tool_name = llm_service.choose_tool(question, state, TOOL_REGISTRY)

    if tool_name:
        for tool in TOOL_REGISTRY:
            if tool["name"] == tool_name:
                return tool

    return _keyword_choose_tool(question, state)


def dispatch_tool(question: str, state: Dict[str, Any]) -> Dict[str, Optional[str]]:
    tool = choose_tool(question, state)
    if tool is None:
        return {"tool_name": None, "tool_output": None}

    try:
        output = tool["executor"](state)
        return {"tool_name": tool["name"], "tool_output": output}
    except Exception as e:
        print(f"Erreur lors de l'exécution du tool {tool['name']}: {e}")
        return {"tool_name": tool["name"], "tool_output": f"Erreur: {str(e)}"}
