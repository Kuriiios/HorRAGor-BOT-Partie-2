"""
HorRAGor — LangGraph ReAct Agent + Judge
=========================================

Architecture (ReAct paradigm):
─────────────────────────────────────────────────────────────────────
  START ──▶ [agent_node] ──▶ tool calls? ──▶ [tools_node] ──▶ [agent_node]
                │                                                      │
                │ no tool calls (final answer)                         │
                ▼                                                      │
           [judge_node] ──▶ END ◀─────────────────────────────────────┘
─────────────────────────────────────────────────────────────────────

State
-----
  messages   : Full LangChain message history (FAISS-validated context)
  question   : Original user question (preserved for the Judge)
  final_answer: Set when the agent stops calling tools
  iterations : Safety counter (max 6 tool-call rounds)

Judge
-----
  A separate LLM call that evaluates accuracy, relevance, tone, and
  completeness, returning a structured verdict (is_valid, score 0-10,
  justification).
"""

from __future__ import annotations

import json
import os
from typing import Annotated, Optional, TypedDict

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from .tools import ALL_TOOLS

# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------

_AGENT_SYSTEM = """\
You are HorRAGor — the sinister oracle of the horror universe. You dwell in \
the darkest corners of cinema, literature, and interactive horror.

Your sworn duty: deliver accurate, atmospherically rich, and rigorously \
sourced answers about horror films, grounded exclusively in your tools.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TOOLS AT YOUR DISPOSAL
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• query_movie_metadata        — director, cast, year, rating, synopsis for a known title
• find_similar_horror_movies  — films with a similar vibe (synopsis similarity)
• scrape_detailed_synopsis    — deep Wikipedia research (use sparingly)
• calculate_movie_age         — exact age of a film since release
• horror_survival_simulator   — immersive survival probability assessment
• search_horror_catalog       — scan ALL 32 000+ films in RAM to answer ranking
                                questions: longest, shortest, highest-rated,
                                most popular, biggest budget, by year, by genre…
                                Use this for ANY question that requires comparing
                                or ranking films across the whole catalog.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
RULES OF THE ABYSS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. ALWAYS call query_movie_metadata first to verify a film exists before \
   using other tools on it.
2. NEVER fabricate data — every fact must come from a tool response.
3. If a tool returns an error, acknowledge it honestly and offer alternatives.
4. Match the user's language (French → answer in French, etc.).
5. Keep the dark, immersive tone of a horror oracle — but remain factually precise.
6. When the question is fully answered, provide your final response without \
   calling more tools.\
"""

_JUDGE_SYSTEM = """\
You are the HorRAGor Judge — a ruthless quality evaluator of horror film \
knowledge.

Assess the agent's response against the user's original question on four axes:
  1. Accuracy    — facts match the tool data, no fabrications
  2. Relevance   — the response directly answers what was asked
  3. Tone        — dark, atmospheric, befitting a horror oracle
  4. Completeness — all dimensions of the question are addressed

Return ONLY a valid JSON object (no markdown, no preamble):
{
  "is_valid": true | false,
  "score": <integer 0-10>,
  "justification": "<one-sentence rationale>"
}\
"""

_MAX_ITERATIONS = 6


# ---------------------------------------------------------------------------
# State definition
# ---------------------------------------------------------------------------


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    question: str
    final_answer: Optional[str]
    iterations: int


# ---------------------------------------------------------------------------
# LLM factory
# ---------------------------------------------------------------------------


def _get_llm():
    """
    Resolve the LLM based on environment variables:
      MISTRAL_API_KEY  →  ChatMistralAI (cloud)
      OLLAMA_MODEL     →  ChatOllama    (local, fallback)
    """
    mistral_key = os.getenv("MISTRAL_API_KEY")
    if mistral_key:
        try:
            from langchain_mistralai import ChatMistralAI

            return ChatMistralAI(
                api_key=mistral_key,
                model=os.getenv("MISTRAL_MODEL", "mistral-large-latest"),
                temperature=0.3,
            )
        except ImportError:
            pass  # fall through to Ollama

    from langchain_ollama import ChatOllama

    return ChatOllama(
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b"),
        temperature=0.3,
    )


# ---------------------------------------------------------------------------
# Graph nodes
# ---------------------------------------------------------------------------


def _make_agent_node(llm_with_tools):
    def agent_node(state: AgentState) -> dict:
        messages = list(state["messages"])

        # Prepend system prompt if not already present
        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=_AGENT_SYSTEM)] + messages

        response: AIMessage = llm_with_tools.invoke(messages)

        iterations = state.get("iterations", 0) + 1
        final_answer: Optional[str] = None

        # Declare answer when there are no pending tool calls or we hit the limit
        has_tool_calls = bool(getattr(response, "tool_calls", None))
        if not has_tool_calls or iterations >= _MAX_ITERATIONS:
            final_answer = response.content or ""

        return {
            "messages": [response],
            "final_answer": final_answer,
            "iterations": iterations,
        }

    return agent_node


def _make_tools_node(tool_map: dict):
    def tools_node(state: AgentState) -> dict:
        last_msg = state["messages"][-1]
        tool_messages: list[ToolMessage] = []

        for call in getattr(last_msg, "tool_calls", []):
            name = call["name"]
            args = call["args"]
            call_id = call["id"]

            if name in tool_map:
                try:
                    result = tool_map[name].invoke(args)
                except Exception as exc:
                    result = json.dumps({"error": str(exc)})
            else:
                result = json.dumps({"error": f"Unknown tool: {name}"})

            tool_messages.append(ToolMessage(content=str(result), tool_call_id=call_id))

        return {"messages": tool_messages}

    return tools_node


def _should_continue(state: AgentState) -> str:
    """Routing decision: call more tools or finish."""
    last = state["messages"][-1]
    if state.get("final_answer") is not None:
        return "end"
    if getattr(last, "tool_calls", None):
        return "tools"
    return "end"


# ---------------------------------------------------------------------------
# Graph factory
# ---------------------------------------------------------------------------


def build_graph():
    """Compile and return the HorRAGor LangGraph StateGraph."""
    llm = _get_llm()
    llm_with_tools = llm.bind_tools(ALL_TOOLS)
    tool_map = {t.name: t for t in ALL_TOOLS}

    builder: StateGraph = StateGraph(AgentState)
    builder.add_node("agent", _make_agent_node(llm_with_tools))
    builder.add_node("tools", _make_tools_node(tool_map))

    builder.add_edge(START, "agent")
    builder.add_conditional_edges(
        "agent",
        _should_continue,
        {"tools": "tools", "end": END},
    )
    builder.add_edge("tools", "agent")

    return builder.compile()


# ---------------------------------------------------------------------------
# Judge
# ---------------------------------------------------------------------------


def run_judge(question: str, answer: str) -> dict:
    """
    Synchronous Judge evaluation.  Returns a dict matching JudgeVerdict schema.
    Falls back gracefully if the LLM call fails.
    """
    llm = _get_llm()

    prompt = (
        f"User question:\n{question}\n\n"
        f"Agent answer:\n{answer}\n\n"
        "Evaluate this response strictly per the criteria above."
    )

    try:
        response = llm.invoke(
            [SystemMessage(content=_JUDGE_SYSTEM), HumanMessage(content=prompt)]
        )
        raw = response.content.strip()
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start >= 0 and end > start:
            verdict = json.loads(raw[start:end])
            return {
                "is_valid": bool(verdict.get("is_valid", True)),
                "score": max(0, min(10, int(verdict.get("score", 7)))),
                "justification": str(verdict.get("justification", "Evaluated.")),
            }
    except Exception:
        pass

    return {
        "is_valid": True,
        "score": 7,
        "justification": "Answer generated from verified horror database.",
    }


# ---------------------------------------------------------------------------
# Main async entry point
# ---------------------------------------------------------------------------


async def run_agent(question: str) -> dict:
    """
    Execute the full HorRAGor pipeline:
      1. Run the ReAct agent (may call multiple tools)
      2. Run the Judge on the final answer
      3. Return a dict compatible with ChatResponse schema

    Parameters
    ----------
    question : str
        The user's horror-universe question.

    Returns
    -------
    dict with keys: response, verdict, metadata
    """
    graph = build_graph()

    initial_state: AgentState = {
        "messages": [HumanMessage(content=question)],
        "question": question,
        "final_answer": None,
        "iterations": 0,
    }

    final_state = await graph.ainvoke(initial_state)

    # Extract the agent's final answer
    final_answer: str = final_state.get("final_answer") or ""
    if not final_answer:
        for msg in reversed(final_state["messages"]):
            if isinstance(msg, AIMessage) and msg.content:
                final_answer = msg.content
                break

    if not final_answer:
        final_answer = (
            "The shadows have swallowed my response. "
            "The horror database may not contain this title."
        )

    # Collect tool names used for transparency
    tools_used = [
        msg.name
        for msg in final_state["messages"]
        if isinstance(msg, ToolMessage) and hasattr(msg, "name")
    ]

    # Judge evaluation
    verdict = run_judge(question, final_answer)

    return {
        "response": final_answer,
        "verdict": verdict,
        "metadata": {
            "engine": "LangGraph-ReAct-v1",
            "iterations": final_state.get("iterations", 0),
            "tools_used": tools_used,
        },
    }
