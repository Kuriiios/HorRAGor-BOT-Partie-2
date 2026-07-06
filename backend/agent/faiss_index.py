"""
HorRAGor — FAISS In-Memory Movie Name Router
============================================
Builds a TF-IDF + FAISS index from all movie titles in the dataset.
Acts as a fast "router" to:
  - Validate a movie exists before hitting heavier tools
  - Resolve user-typed titles to canonical IDs (tolerates typos)

Architecture:
  - Vectorizer : TF-IDF with character n-grams (robust to typos)
  - Index      : FAISS IndexFlatIP (inner product ≡ cosine similarity
                  on L2-normalised vectors)
  - Singleton  : Built once on first access, shared across all requests
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

import faiss
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

# ---------------------------------------------------------------------------
# Data paths — resolved relative to project root
# ---------------------------------------------------------------------------
_MODULE_DIR = Path(__file__).resolve().parent          # backend/agent/
_PROJECT_ROOT = _MODULE_DIR.parent.parent              # project root

# 02_intermediate is the full reconciled dataset (32k+ films)
# 01_raw is a 3-row sample — used only as last-resort fallback
_DATA_PRIMARY = _PROJECT_ROOT / "data" / "02_intermediate" / "aggregated_movies.csv"
_DATA_FALLBACK = _PROJECT_ROOT / "data" / "01_raw" / "aggregated_movies.csv"
_DATA_ENV = os.getenv("HORRAGOR_DATA_PATH", str(_DATA_PRIMARY))


class MovieFaissRouter:
    """
    In-memory FAISS router: movie title → (id, canonical_title).

    Usage
    -----
    router = get_router()
    matches = router.find_movie("The Shining", top_k=3)
    movie   = router.get_movie_by_id(movie_id)
    """

    def __init__(self, csv_path: str | Path) -> None:
        self.df = self._load(csv_path)
        # Reset index so positional iloc aligns with FAISS result indices
        self.df = self.df.reset_index(drop=True)

        self._titles: list[str] = self.df["title"].fillna("").tolist()
        # Drop rows where id is NaN before converting to int
        self.df = self.df.dropna(subset=["id"])
        self._ids: list[int] = self.df["id"].astype(float).astype(int).tolist()
        self._titles = self.df["title"].fillna("").tolist()

        self._vectorizer, self._index = self._build_index()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _load(path: str | Path) -> pd.DataFrame:
        """Load CSV with encoding and bad-line tolerance."""
        for enc in ("utf-8", "latin-1"):
            try:
                df = pd.read_csv(
                    path,
                    encoding=enc,
                    low_memory=False,
                    on_bad_lines="skip",
                )
                if "title" in df.columns and "id" in df.columns:
                    return df
            except Exception:
                continue
        raise FileNotFoundError(f"Cannot load horror dataset from: {path}")

    def _build_index(self) -> tuple[TfidfVectorizer, faiss.IndexFlatIP]:
        """
        Build a TF-IDF character n-gram index over movie titles.
        Character n-grams make the index robust to spelling variations
        (e.g. "Shinning" will still match "The Shining").
        """
        vectorizer = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(2, 4),
            max_features=15_000,
            sublinear_tf=True,
        )
        title_matrix = vectorizer.fit_transform(self._titles)
        dense: np.ndarray = title_matrix.toarray().astype(np.float32)

        # L2-normalise for cosine similarity via inner product
        norms = np.linalg.norm(dense, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        dense /= norms

        dim = dense.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(dense)

        return vectorizer, index

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def find_movie(
        self, query: str, top_k: int = 1
    ) -> list[dict]:
        """
        Find the most similar movie title(s) for a free-text query.

        Returns
        -------
        list of dicts with keys: id, title, score  (score ∈ [0, 1])
        """
        vec = self._vectorizer.transform([query]).toarray().astype(np.float32)
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec /= norm

        distances, indices = self._index.search(vec, top_k)

        results: list[dict] = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx != -1:
                results.append(
                    {
                        "id": self._ids[idx],
                        "title": self._titles[idx],
                        "score": float(dist),
                    }
                )
        return results

    def get_movie_by_id(self, movie_id: int) -> Optional[pd.Series]:
        """Return the full DataFrame row for a given movie id, or None."""
        mask = self.df["id"] == movie_id
        rows = self.df[mask]
        return rows.iloc[0] if len(rows) > 0 else None

    @property
    def dataframe(self) -> pd.DataFrame:
        """Expose the full DataFrame for bulk operations (e.g. similarity)."""
        return self.df


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------
_router: Optional[MovieFaissRouter] = None


def get_router() -> MovieFaissRouter:
    """
    Return (and lazily build) the global FAISS router singleton.
    Thread-safe for read-only use after first initialisation.
    """
    global _router
    if _router is None:
        # Resolve data path: env override → 02_intermediate → 01_raw fallback
        candidates = [_DATA_ENV, str(_DATA_PRIMARY), str(_DATA_FALLBACK)]
        path = next((p for p in candidates if Path(p).exists()), str(_DATA_FALLBACK))
        _router = MovieFaissRouter(path)
    return _router
