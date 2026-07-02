from backend.services.supabase_service import get_supabase_client


def find_similar_horror_movies(
    movie_id: int,
    k: int = 5
):
    try:
        response = get_supabase_client().rpc(
            "match_movies",
            {
                "movie_id_input": movie_id,
                "match_count": k
            }
        ).execute()

        return response.data or []
    except Exception:
        return []