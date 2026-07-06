"""
HorRAGor BOT — FastAPI Backend
================================
Single source of truth for all agent logic.
The frontend calls POST /chat exclusively; no LLM or DB access escapes this module.
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from backend.api_schemas import ChatRequest, ChatResponse, JudgeVerdict
from backend.agent import run_agent
from backend.agent.faiss_index import get_router
import logging
import os
from pathlib import Path
from contextlib import asynccontextmanager

# 1. Define log directory and file name
LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)  # Creates the 'logs' folder if it doesn't exist
LOG_FILE = LOG_DIR / "horragor_backend.log"

# 2. Configure logging to handle both File and Console output
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),  # Writes to your file
        logging.StreamHandler()                            # Keeps showing logs in terminal
    ]
)

logger = logging.getLogger(__name__)

# ==============================================================================
# OPTIONAL SUPABASE — initialised only if credentials are provided
# All keys remain strictly server-side.
# ==============================================================================
_SUPABASE_URL = os.getenv("SUPABASE_URL")
_SUPABASE_KEY = os.getenv("SUPABASE_KEY")
_supabase_client = None

if _SUPABASE_URL and _SUPABASE_KEY:
    try:
        from supabase import create_client
        _supabase_client = create_client(_SUPABASE_URL, _SUPABASE_KEY)
        logger.info("Supabase client initialised.")
    except Exception as exc:
        logger.warning("Supabase unavailable: %s", exc)
else:
    logger.info("Supabase credentials not set — using local dataset only.")


# ==============================================================================
# LIFESPAN: warm-up FAISS index at startup so the first request isn't slow
# ==============================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🩸 HorRAGor warming up FAISS router…")
    try:
        router = get_router()
        logger.info("FAISS router ready — %d films indexed.", len(router.dataframe))
    except Exception as exc:
        logger.error("FAISS router failed to initialise: %s", exc)
    yield
    logger.info("🩸 HorRAGor shutting down.")


# ==============================================================================
# APPLICATION
# ==============================================================================
app = FastAPI(
    title="🩸 HorRAGor BOT — Backend API",
    description=(
        "Asynchronous REST API orchestrating a LangGraph ReAct agent "
        "with FAISS routing, 5 horror-specialised tools, and a Judge node."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

# CORS — restrict in production to your Streamlit origin
_ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)


# ==============================================================================
# CHAT ENDPOINT — POST /chat
# ==============================================================================
@app.post(
    "/chat",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute the HorRAGor ReAct agent and return the Judge-validated response",
)
async def process_chat_message(request: ChatRequest) -> ChatResponse:
    """
    Pipeline:
      1. Receive and validate the user question (Pydantic).
      2. Invoke the LangGraph ReAct agent (may call multiple tools).
      3. Run the Judge LLM to score the answer.
      4. Return the structured, validated response.
    """
    try:
        result = await run_agent(request.question)
        logger.info(result)

        verdict = JudgeVerdict(
            is_valid=result["verdict"]["is_valid"],
            score=result["verdict"]["score"],
            justification=result["verdict"]["justification"],
        )

        logger.info(
            "Agent completed for question: %s | Verdict: %s | Score: %.2f",
            request.question,
            verdict.is_valid,
            verdict.score,
        )

        return ChatResponse(
            response=result["response"],
            verdict=verdict,
            metadata=result.get("metadata"),
        )

    except Exception as exc:
        logger.exception("Agent execution failed for question: %s", request.question)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent error: {exc}",
        ) from exc


# ==============================================================================
# HEALTH CHECK — GET /health
# ==============================================================================
@app.get("/health", status_code=status.HTTP_200_OK)
async def health_check() -> dict:
    """Quick liveness probe. Returns FAISS router and Supabase status."""
    faiss_ok = False
    try:
        router = get_router()
        faiss_ok = len(router.dataframe) > 0
    except Exception:
        pass

    return {
        "status": "healthy",
        "faiss_router": "ready" if faiss_ok else "error",
        "supabase": "connected" if _supabase_client else "not configured",
    }
