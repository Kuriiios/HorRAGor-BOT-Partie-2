import httpx
import time


def ask_agent(question: str):
    api_url = "http://localhost:8000/chat"
    timeout = httpx.Timeout(connect=10.0, read=120.0, write=30.0, pool=10.0)
    last_error = None

    for attempt in range(2):
        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.post(
                    api_url,
                    json={
                        "question": question
                    }
                )
            break
        except httpx.ConnectError as exc:
            last_error = RuntimeError(
                "Impossible de se connecter au backend (http://localhost:8000). "
                "Vérifiez que uvicorn est bien lancé."
            )
        except httpx.ReadTimeout as exc:
            last_error = RuntimeError(
                "Le backend met trop de temps à répondre (timeout lecture 120s)."
            )
        except httpx.RequestError as exc:
            last_error = RuntimeError(f"Erreur réseau vers le backend: {exc!s}")

        if attempt == 0:
            # Petit retry pour lisser les délais ponctuels du premier appel modèle.
            time.sleep(1.0)
            continue
        raise last_error
    else:
        raise last_error or RuntimeError("Erreur réseau inconnue vers le backend.")

    if response.status_code != 200:
        try:
            error_body = response.json()
        except ValueError:
            error_body = response.text

        detail = error_body.get("detail") if isinstance(error_body, dict) else error_body
        raise RuntimeError(f"Erreur API {response.status_code}: {detail}")

    try:
        return response.json()
    except ValueError as exc:
        raise RuntimeError(
            "Réponse invalide du backend (JSON illisible)."
        ) from exc