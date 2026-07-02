from backend.services.faiss_service import _default_movie_catalog
from backend.services.supabase_service import get_supabase_client


def query_movie_metadata(movie_id: int):
    try:
        response = (
            get_supabase_client()
            .table("movies")
            .select("*")
            .eq("id", movie_id)
            .execute()
        )

        records = response.data or []
        if records:
            return records[0]
    except Exception:
        # Fallback local si Supabase n'est pas disponible.
        pass

    for movie in _default_movie_catalog():
        if movie.get("id") == movie_id:
            return {
                "id": movie_id,
                "title": movie.get("title"),
                "genre": "Horror",
                "release_year": None,
                "director": None,
                "description": "Métadonnées minimales disponibles en mode local.",
                "average_rating": None,
            }

    return None