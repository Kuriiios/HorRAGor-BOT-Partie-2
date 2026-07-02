import pytest

from backend.tools.tool_registry import choose_tool, dispatch_tool


class DummyLLM:
    def choose_tool(self, question, state, tools):
        return "age_tool"


class NoOpLLM:
    def choose_tool(self, question, state, tools):
        return None


def test_choose_tool_uses_llm(monkeypatch):
    monkeypatch.setattr(
        'backend.tools.tool_registry.get_llm_service',
        lambda: DummyLLM(),
    )

    state = {"movie_year": 2005}
    tool = choose_tool("Quel âge a ce film ?", state)

    assert tool is not None
    assert tool["name"] == "age_tool"

    result = dispatch_tool("Quel âge a ce film ?", state)
    assert result["tool_name"] == "age_tool"
    assert "ans" in result["tool_output"]


def test_choose_tool_falls_back_to_keyword(monkeypatch):
    monkeypatch.setattr(
        'backend.tools.tool_registry.get_llm_service',
        lambda: NoOpLLM(),
    )

    state = {"movie_year": 2010}
    tool = choose_tool("Quel âge a le film ?", state)

    assert tool is not None
    assert tool["name"] == "age_tool"
