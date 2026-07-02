from typing import TypedDict


class AgentState(TypedDict, total=False):
    question: str
    movie_id: int | None
    movie_title: str | None
    movie_year: int | str | None
    movie_director: str | None
    movie_genre: str | None
    similar_movies: list[dict] | None
    tool_action: str | None
    tool_output: str | None
    response: str
    detail: str
    success: bool
    verdict: str