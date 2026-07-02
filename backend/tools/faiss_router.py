# backend/tools/faiss_router.py
import re
from typing import List

from backend.services.faiss_service import film_titles, search_movie_id


def _candidate_queries(query: str) -> List[str]:
    candidates: List[str] = []
    raw = (query or "").strip()
    if not raw:
        return candidates

    candidates.append(raw)

    # 1) Capture text inside quotes.
    quoted_parts = re.findall(r"[\"']([^\"']{2,80})[\"']", raw)
    candidates.extend([part.strip() for part in quoted_parts if part.strip()])

    lowered = raw.lower()

    # 2) If a known title appears in the question, prioritize it.
    for title in film_titles:
        if title and title.lower() in lowered:
            candidates.append(title)

    # 3) Extract tail after common French patterns.
    patterns = [
        r"(?:film\s+)?(?:de|du|d')\s+(.+)$",
        r"(?:sur|concernant|a propos de|à propos de)\s+(.+)$",
    ]
    for pattern in patterns:
        match = re.search(pattern, lowered)
        if match:
            phrase = match.group(1).strip(" ?!.,;:\")")
            if len(phrase) >= 2:
                candidates.append(phrase)

    # Deduplicate while preserving order.
    seen = set()
    ordered: List[str] = []
    for candidate in candidates:
        key = candidate.lower().strip()
        if key and key not in seen:
            seen.add(key)
            ordered.append(candidate)
    return ordered


def search_film(query: str):
    """Routeur FAISS: tente plusieurs variantes de requête pour mieux détecter un titre."""
    for candidate in _candidate_queries(query):
        movie_id = search_movie_id(candidate)
        if movie_id is not None:
            return movie_id
    return None