"""
supabase_tools.py — Standalone LangChain tools backed by Supabase.

These tools are intentionally separate from backend/agent/tools.py so the core
agent is never broken if Supabase is not configured.

Usage:
    from scripts.supabase_tools import query_movie_metadata_supabase

The tools can be added to ANY LangGraph / LangChain agent that already imports
from backend.agent.tools, e.g.:

    from backend.agent.tools import ALL_TOOLS
    from scripts.supabase_tools import (
        query_movie_metadata_supabase,
        find_similar_via_supabase_tool,
    )
    tools = ALL_TOOLS + [query_movie_metadata_supabase, find_similar_via_supabase_tool]
"""

import json
import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.tools import tool

# Load .env from project root when running standalone
_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(_ROOT / ".env")


@lru_cache(maxsize=1)
def _get_client():
    """Lazily create and cache the Supabase client."""
    from supabase import create_client
    url = os.environ["SUPABASE_URL"]
    key = os.environ["SUPABASE_KEY"]
    return create_client(url, key)


# ──────────────────────────────────────────────────────────────────────────────
# Tool 1 — metadata lookup via Supabase
# ──────────────────────────────────────────────────────────────────────────────

@tool
def query_movie_metadata_supabase(movie_name: str) -> str:
    """Look up a horror movie's metadata (director, cast, rating, synopsis)
    directly from the Supabase database.

    Args:
        movie_name: The title of the horror movie to look up.

    Returns:
        JSON string with id, title, director, vote_average, vote_count,
        release_date, runtime, genre_names, overview fields, or an error message.
    """
    try:
        client = _get_client()
        resp = (
            client.table("horror_movies")
            .select(
                "id, title, overview, release_date, genre_names, "
                "vote_average, vote_count, runtime, director"
            )
            .ilike("title", f"%{movie_name}%")
            .order("vote_count", desc=True)
            .limit(1)
            .execute()
        )
        if not resp.data:
            return json.dumps(
                {"error": f"No movie found matching '{movie_name}' in Supabase."}
            )

        row = resp.data[0]
        return json.dumps(
            {
                "id":           row.get("id"),
                "title":        row.get("title", "Unknown"),
                "director":     row.get("director", "Unknown"),
                "vote_average": row.get("vote_average", 0),
                "vote_count":   row.get("vote_count", 0),
                "release_date": row.get("release_date", "Unknown"),
                "runtime":      row.get("runtime", 0),
                "genre_names":  row.get("genre_names", ""),
                "overview":     (row.get("overview", "") or "")[:500],
                "source":       "supabase",
            },
            ensure_ascii=False,
            indent=2,
        )

    except KeyError:
        return json.dumps({"error": "SUPABASE_URL or SUPABASE_KEY not set in environment."})
    except Exception as exc:
        return json.dumps({"error": str(exc)})


# ──────────────────────────────────────────────────────────────────────────────
# Tool 2 — pgvector similarity search via Supabase
# ──────────────────────────────────────────────────────────────────────────────

@tool
def find_similar_via_supabase_tool(movie_name: str, k: int = 5) -> str:
    """Find k horror movies similar to the given movie using pgvector dense
    embeddings stored in Supabase.

    Args:
        movie_name: Reference movie title.
        k: Number of similar movies to return (default 5).

    Returns:
        JSON list of similar movies with title, release_date, genre_names,
        vote_average, similarity score, and a short overview excerpt;
        or an error message.
    """
    try:
        client = _get_client()

        # Step 1 — find the reference movie row
        resp = (
            client.table("horror_movies")
            .select("id, title, overview, embedding")
            .ilike("title", f"%{movie_name}%")
            .order("vote_count", desc=True)
            .limit(1)
            .execute()
        )
        if not resp.data:
            return json.dumps(
                {"error": f"Movie '{movie_name}' not found in Supabase."}
            )

        ref     = resp.data[0]
        ref_id  = ref["id"]

        # Step 2 — use stored embedding if available, else embed the overview
        if ref.get("embedding"):
            query_vec = ref["embedding"]
        else:
            # Reuse the shared embedding helper from backend
            from backend.supabase_vector import _get_embeddings  # type: ignore
            emb_model = _get_embeddings()
            query_vec = emb_model.embed_query(ref.get("overview") or movie_name)

        # Step 3 — pgvector RPC call
        similar = client.rpc(
            "find_similar_movies",
            {
                "query_embedding": query_vec,
                "ref_movie_id":    ref_id,
                "match_count":     k,
            },
        ).execute()

        if not similar.data:
            return json.dumps([])

        return json.dumps(
            [
                {
                    "title":        m.get("title"),
                    "release_date": m.get("release_date"),
                    "genre_names":  m.get("genre_names"),
                    "vote_average": m.get("vote_average"),
                    "similarity":   round(float(m.get("similarity", 0)), 3),
                    "overview":     (m.get("overview") or "")[:200],
                    "source":       "supabase-pgvector",
                }
                for m in similar.data
            ],
            ensure_ascii=False,
            indent=2,
        )

    except KeyError:
        return json.dumps({"error": "SUPABASE_URL or SUPABASE_KEY not set in environment."})
    except Exception as exc:
        return json.dumps({"error": str(exc)})
