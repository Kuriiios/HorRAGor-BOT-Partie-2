from langgraph.graph import StateGraph

from backend.graph.state import AgentState
from backend.graph.nodes import judge_node, llm_node, metadata_node, tool_dispatcher_node

builder = StateGraph(AgentState)

builder.add_sequence(
    [
        ("metadata", metadata_node),
        ("tool_dispatcher", tool_dispatcher_node),
        ("llm", llm_node),
        ("judge", judge_node),
    ]
)

builder.set_entry_point("metadata")
builder.set_finish_point("judge")

graph = builder.compile()