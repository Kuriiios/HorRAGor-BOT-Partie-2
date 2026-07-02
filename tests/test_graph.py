from backend.graph.nodes import llm_node, tool_dispatcher_node


class FakeLLMService:
    def synthesize_response(self, question, state):
        return "Réponse finale LLM."


def test_tool_dispatcher_node_applies_tool(monkeypatch):
    monkeypatch.setattr(
        'backend.graph.nodes.dispatch_tool',
        lambda question, state: {
            'tool_name': 'age_tool',
            'tool_output': 'Ce film est sorti il y a 18 ans.',
        },
    )

    state = {
        'question': 'Quel âge a le film ?',
        'movie_id': 1,
        'response': 'Résumé initial.',
    }

    output = tool_dispatcher_node(state)

    assert output['tool_action'] == 'age_tool'
    assert 'Ce film est sorti il y a 18 ans.' in output['response']


def test_llm_node_generates_final_answer(monkeypatch):
    monkeypatch.setattr(
        'backend.graph.nodes.get_llm_service',
        lambda: FakeLLMService(),
    )

    state = {
        'question': 'Donne-moi un résumé final.',
        'movie_id': 1,
        'movie_title': 'It',
        'response': 'Résumé initial.',
    }

    output = llm_node(state)
    assert output['response'] == 'Réponse finale LLM.'
