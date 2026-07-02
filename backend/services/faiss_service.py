import logging
from typing import Any, Dict, List, Optional

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from backend.services.supabase_service import get_supabase_client

logger = logging.getLogger(__name__)

MOVIES_TABLE = "movies"
SIMILARITY_THRESHOLD = 0.65

model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

index: Optional[faiss.IndexFlatIP] = None
film_ids: List[int] = []
film_titles: List[str] = []


def _build_index(titles: List[str]) -> faiss.IndexFlatIP:
    embeddings = model.encode(
        titles,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )
    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(np.array(embeddings, dtype=np.float32))
    return index


def _load_movies_from_supabase() -> List[Dict[str, Any]]:
    try:
        response = (
            get_supabase_client()
            .table(MOVIES_TABLE)
            .select("id,title")
            .execute()
        )

        movies = response.data or []
        if not isinstance(movies, list):
            logger.warning(
                "Réponse Supabase inattendue lors du chargement des films : %r",
                movies,
            )
            return []

        return movies
    except Exception as exc:
        logger.warning("Impossible de charger les films depuis Supabase : %s", exc)
        return []


def _default_movie_catalog() -> List[Dict[str, Any]]:
    return [
        {"id": 1, "title": "The Conjuring"},
        {"id": 2, "title": "Hereditary"},
        {"id": 3, "title": "It"},
        {"id": 4, "title": "The Shining"},
        {"id": 5, "title": "The Ring"},
        {"id": 6, "title": "Insidious"},
        {"id": 7, "title": "Sinister"},
        {"id": 8, "title": "The Exorcist"},
        {"id": 9, "title": "Saw"},
        {"id": 10, "title": "A Nightmare on Elm Street"},
        {"id": 11, "title": "The Babadook"},
        {"id": 12, "title": "Get Out"},
    ]


def initialize_faiss_index() -> None:

    global index, film_ids, film_titles

    movies = _load_movies_from_supabase()
    if not movies:
        logger.info("Aucun film chargé depuis Supabase ; utilisation du catalogue local de secours.")

        movies = _default_movie_catalog()

    film_titles = [
        movie["title"]
        for movie in movies
        if movie.get("title")
    ]

    film_ids = [
        movie["id"]
        for movie in movies
        if movie.get("title")
    ]

    if not film_titles:

        logger.error("Impossible d'initialiser FAISS : aucune donnée de films disponible.")

        index = None

        return

    index = _build_index(film_titles)
    logger.info("Index FAISS local initialisé avec %d films.", len(film_titles))


def _normalize_text(text: str) -> str:
    return " ".join(
        word.strip().lower() for word in text.split()
        if word.strip()
    )


def search_movie_id(
    query: str,
    top_k: int = 1,
    threshold: float = SIMILARITY_THRESHOLD,
) -> Optional[int]:
    if index is None:
        logger.warning("Recherche FAISS impossible : index non initialisé.")
        return None

    normalized_query = _normalize_text(query)
    if normalized_query:
        for idx, title in enumerate(film_titles):
            normalized_title = _normalize_text(title)
            if normalized_query == normalized_title:
                logger.info("Film trouvé par correspondance exacte : %s", title)
                return film_ids[idx]
            if normalized_title in normalized_query or normalized_query in normalized_title:
                logger.info("Film trouvé par correspondance partielle : %s", title)
                return film_ids[idx]

    vector = model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True,
    ).astype(np.float32)

    distances, indices = index.search(vector, k=top_k)
    best_idx = int(indices[0][0])

    best_score = float(distances[0][0])

    if best_idx < 0:
        logger.debug("FAISS SEARCH - Aucun résultat")
        return None

    if best_score >= threshold:
        logger.info("Film trouvé ID=%s avec score=%s", film_ids[best_idx], best_score)
        return film_ids[best_idx]

    logger.debug("Score FAISS trop faible : %s", best_score)
    return None


initialize_faiss_index()