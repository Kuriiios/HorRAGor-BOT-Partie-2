from fastapi.testclient import TestClient

from backend.main import app


def test_chat_route_returns_chat_response(monkeypatch):
    monkeypatch.setattr(
        'backend.api.routes.graph.invoke',
        lambda state: {
            'response': 'Réponse test',
            'movie_id': 1,
            'movie_title': 'Hereditary',
            'tool_action': 'age_tool',
            'tool_output': 'Ce film est sorti il y a 18 ans.',
            'verdict': 'accepted',
            'success': True,
            'detail': 'Test OK',
        },
    )

    client = TestClient(app)
    response = client.post('/chat', json={'question': 'Que sais-tu ?'})

    assert response.status_code == 200
    body = response.json()
    assert body['response'] == 'Réponse test'
    assert body['movie_title'] == 'Hereditary'
    assert body['tool_action'] == 'age_tool'
    assert body['tool_output'] == 'Ce film est sorti il y a 18 ans.'
