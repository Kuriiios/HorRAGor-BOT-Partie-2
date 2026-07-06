"""
HorRAGor — Supabase pgvector Similarity Search (Optional Module)
=================================================================
Provides dense-embedding-based movie similarity via Supabase + pgvector.
Used by find_similar_horror_movies when:
  - SUPABASE_URL and SUPABASE_KEY environment variables are set
  - The horror_movies table has been populated (run scripts/supabase_setup.ipynb)

Falls back gracefully to local TF-IDF when Supabase is not configured or
the requested movie is not in the remote table.

Embedding models supported (auto-detected from env):
  - Ollama  : nomic-embed-text (768 dims) — default, local, free
  - Mistral : mistral-embed   (1024 dims) — set MISTRAL_API_KEY to use
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Optional

# ---------------------------------------------------------------------------
# Availability check
# ---------------------------------------------------------------------------


def is_supabase_available() -> bool:
    """Return True only if both Supabase credentials are set."""
    return bool(os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_KEY"))


# ---------------------------------------------------------------------------
# Supabase client (lazy singleton)
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)
def _get_client():
    from supabase import create_client
    return create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))


# ---------------------------------------------------------------------------
# Embedding model (lazy singleton)
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)
def _get_embeddings():
    """
    Return a LangChain Embeddings object depending on configuration.
    Priority: MISTRAL_API_KEY → Ollama nomic-embed-text
    """
    if os.getenv("MISTRAL_API_KEY"):
        from langchain_mistralai import MistralAIEmbeddings
        return MistralAIEmbeddings(
            api_key=os.getenv("MISTRAL_API_KEY"),
            model="mistral-embed",
        )

    from langchain_ollama import OllamaEmbeddings
    return OllamaEmbeddings(
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        model=os.getenv("EMBED_MODEL", "nomic-embed-text"),
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def embed_text(text: str) -> list[float]:
    """Embed a single text string using the configured model."""
    return _get_embeddings().embed_query(text)


def find_similar_via_supabase(
    movie_id: int,
    ref_overview: str,
    k: int = 5,
) -> Optional[list[dict]]:
    """
    Find the k most similar horror movies using Supabase pgvector.

    Strategy:
      1. Try to fetch the stored embedding for movie_id from Supabase.
         (avoids re-generating the embedding at query time)
      2. If not found in Supabase, generate the embedding on-the-fly
         from ref_overview using the configured model.
      3. Call the find_similar_movies RPC function in Supabase.

    Parameters
    ----------
    movie_id     : Internal DB id of the reference movie.
    ref_overview : Synopsis text (used as fallback for embedding generation).
    k            : Number of similar movies to return.

    Returns
    -------
    List of dicts or None (None triggers local TF-IDF fallback in tools.py).
    """
    try:
        client = _get_client()

        # ── Step 1: Try to retrieve the stored embedding ─────────────────
        stored = (
            client.table("horror_movies")
            .select("embedding")
            .eq("id", movie_id)
            .execute()
        )
        if stored.data and stored.data[0].get("embedding"):
            query_embedding = stored.data[0]["embedding"]
        else:
            # ── Step 2: Generate embedding on-the-fly ────────────────────
            if not ref_overview:
                return None
            query_embedding = embed_text(ref_overview)

        # ── Step 3: Cosine similarity search via pgvector RPC ────────────
        result = client.rpc(
            "find_similar_movies",
            {
                "query_embedding": query_embedding,
                "ref_movie_id": movie_id,
                "match_count": k,
            },
        ).execute()

        if not result.data:
            return None

        return [
            {
                "id": int(row["id"]),
                "title": row.get("title", ""),
                "release_date": row.get("release_date", ""),
                "genres": row.get("genre_names", ""),
                "vote_average": round(float(row.get("vote_average") or 0), 1),
                "similarity_score": round(float(row.get("similarity") or 0), 4),
                "synopsis_snippet": (row.get("overview") or "")[:200],
                "source": "supabase-pgvector",
            }
            for row in result.data
        ]

    except Exception:
        return None  # Silently fall back to local TF-IDF
