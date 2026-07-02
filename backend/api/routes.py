print("A - routes.py chargé")
import asyncio
from fastapi import APIRouter, HTTPException

from backend.models.request_models import ChatRequest
from backend.models.response_models import ChatResponse, Verdict
from backend.graph.graph_builder import graph

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        result = await asyncio.to_thread(graph.invoke, {"question": request.question})
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur interne du moteur : {exc}")

    response_text = str(result.get("response", ""))
    movie_id = result.get("movie_id")
    movie_title = result.get("movie_title")
    tool_action = result.get("tool_action")
    tool_output = result.get("tool_output")
    verdict_value = result.get("verdict", "rejected")
    detail = result.get("detail") or "Résultat généré par le graphe."
    success = bool(result.get("success", False))

    try:
        verdict = Verdict(verdict_value)
    except ValueError:
        verdict = Verdict.rejected

    return ChatResponse(
        question=request.question,
        response=response_text,
        movie_id=movie_id,
        movie_title=movie_title,
        tool_action=tool_action,
        tool_output=tool_output,
        verdict=verdict,
        success=success,
        detail=detail,
    )
