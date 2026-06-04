import httpx

API_URL = "http://localhost:8000/chat"

async def ask_agent(question: str):

    payload = {
        "question": question
    }

    async with httpx.AsyncClient(timeout=120) as client:

        response = await client.post(
            API_URL,
            json=payload
        )

        response.raise_for_status()

        return response.json()