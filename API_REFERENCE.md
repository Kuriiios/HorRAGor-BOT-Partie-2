# 📡 API REFERENCE - HorRAGor BOT

Base URL: `http://localhost:8000`

Documentation Interactive: `http://localhost:8000/docs` (Swagger UI)

---

## 🔴 POST /chat

Main endpoint for querying the HorRAGor agent.

### Request

```http
POST /chat HTTP/1.1
Host: localhost:8000
Content-Type: application/json

{
  "question": "Parle-moi du film The Shining"
}
```

### Parameters

| Name | Type | Required | Constraints | Description |
|------|------|----------|-------------|-------------|
| question | string | ✅ | 5-1000 chars | User question about horror movies |

### Response (200 OK)

```json
{
  "question": "Parle-moi du film The Shining",
  "response": "The Shining est un chef-d'œuvre du cinéma d'horreur réalisé par Stanley Kubrick en 1980...",
  "movie_id": 123,
  "movie_title": "The Shining",
  "tool_action": "metadata_tool",
  "tool_output": "Réalisateur : Stanley Kubrick; Genre : Psychologique horror; Année de sortie : 1980",
  "verdict": "accepted",
  "success": true,
  "detail": "La réponse a été construite à partir des métadonnées du film et de recommandations similaires."
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| question | string | The original question |
| response | string | Main response from the agent |
| movie_id | integer \| null | ID of the movie found |
| movie_title | string \| null | Title of the movie |
| tool_action | string \| null | Name of tool used |
| tool_output | string \| null | Raw output from tool |
| verdict | string | "accepted" or "rejected" |
| success | boolean | Whether operation succeeded |
| detail | string \| null | Additional context |

### Response Verdicts

- **"accepted"** - High quality response, movie found, enough information
- **"rejected"** - Movie not found, insufficient data, or error

### Example CURL

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "Qui a réalisé The Ring?"}'
```

### Example Python

```python
import httpx

async def ask_horragor(question: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/chat",
            json={"question": question}
        )
        return response.json()

# Usage
result = await ask_horragor("Parle-moi de Hereditary")
print(result["response"])
```

### Example JavaScript

```javascript
async function askHorragor(question) {
  const response = await fetch('http://localhost:8000/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question })
  });
  return response.json();
}

// Usage
const result = await askHorragor('Films similaires à It?');
console.log(result.response);
```

### Error Responses

#### 422 Unprocessable Entity (Invalid Input)

```json
{
  "detail": [
    {
      "loc": ["body", "question"],
      "msg": "ensure this value has at least 5 characters",
      "type": "value_error.string.too_short"
    }
  ]
}
```

#### 500 Internal Server Error

```json
{
  "detail": "Erreur interne du moteur : [error details]"
}
```

---

## 🟠 POST /orchestrate

Trigger the Prefect data orchestration pipeline.

### Request

```http
POST /orchestrate HTTP/1.1
Host: localhost:8000
Content-Type: application/json

{
  "run_name": "horragor_ingestion"
}
```

### Parameters

| Name | Type | Required | Description |
|------|------|----------|-------------|
| run_name | string | ✅ | Name for the Prefect flow run |

### Response (200 OK)

```json
{
  "status": "COMPLETED",
  "flow_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "message": "Orchestration Prefect terminée."
}
```

### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| status | string | Flow state (COMPLETED, RUNNING, FAILED, etc) |
| flow_id | string | UUID of the Prefect flow run |
| message | string | Status message |

### Example CURL

```bash
curl -X POST http://localhost:8000/orchestrate \
  -H "Content-Type: application/json" \
  -d '{"run_name": "horragor_data_pipeline"}'
```

---

## 📊 Data Models

### ChatRequest

```python
class ChatRequest(BaseModel):
    question: str = Field(
        ..., 
        min_length=5, 
        max_length=1000,
        description="Question de l'utilisateur concernant les films d'horreur."
    )
```

### ChatResponse

```python
class ChatResponse(BaseModel):
    question: str
    response: str
    movie_id: Optional[int]
    movie_title: Optional[str]
    tool_action: Optional[str]
    tool_output: Optional[str]
    verdict: Verdict  # "accepted" or "rejected"
    success: bool
    detail: Optional[str]
```

### Verdict Enum

```python
class Verdict(str, Enum):
    accepted = "accepted"
    rejected = "rejected"
```

### OrchestrateRequest

```python
class OrchestrateRequest(BaseModel):
    run_name: str = "horragor_ingestion"
```

---

## 🛠️ Available Tools

When `/chat` endpoint runs, one of these tools may be selected:

| Tool ID | Name | Triggered By | Output |
|---------|------|-------------|--------|
| 1 | recommendation_tool | "similaire", "recommande" | Similar movies list |
| 2 | age_tool | "âge", "année", "sorti" | Film age in years |
| 3 | metadata_tool | "réalisateur", "genre" | Director, genre, year |
| 4 | synopsis_tool | "synopsis", "résumé" | Structured synopsis |
| 5 | scraping_tool | "détail", "anecdote" | Wikipedia info |
| 6 | survival_simulator_tool | "survie", "chance", "et moi" | Survival chances + analysis |

---

## 🔌 Integration Examples

### With Streamlit

```python
import asyncio
import httpx

async def ask_agent(question: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/chat",
            json={"question": question}
        )
        return response.json()

# In Streamlit app
if prompt:
    with st.spinner("Thinking..."):
        result = asyncio.run(ask_agent(prompt))
        st.write(result["response"])
```

### With Discord Bot

```python
import discord
import httpx

@bot.command()
async def horror(ctx, *, question):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/chat",
            json={"question": question}
        )
        data = response.json()
        
    embed = discord.Embed(
        title=data.get("movie_title", "Horror Info"),
        description=data["response"],
        color=discord.Color.dark_red()
    )
    await ctx.send(embed=embed)
```

### With React Frontend

```javascript
const [loading, setLoading] = useState(false);
const [response, setResponse] = useState("");

const handleQuestion = async (question) => {
  setLoading(true);
  try {
    const res = await fetch('http://localhost:8000/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question })
    });
    const data = await res.json();
    setResponse(data.response);
  } catch (error) {
    console.error(error);
  } finally {
    setLoading(false);
  }
};
```

---

## ⚙️ Configuration

### CORS (if needed)

To allow cross-origin requests from different domain:

```python
# In backend/main.py
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production!
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Rate Limiting (if needed)

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/chat")
@limiter.limit("10/minute")
async def chat(request: ChatRequest):
    # ...
```

---

## 📈 Monitoring

### Health Check (if needed)

```python
@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "faiss_index": index is not None,
        "supabase": test_connection()
    }
```

### Metrics (with Prometheus)

```python
from prometheus_client import Counter, Histogram

chat_requests = Counter('horragor_chat_requests_total', 'Total chat requests')
response_time = Histogram('horragor_response_seconds', 'Response time')

@app.post("/chat")
async def chat(request: ChatRequest):
    chat_requests.inc()
    # ...
```

---

## 🔐 Security Best Practices

1. **Never expose .env secrets** in responses
2. **Validate input length** (done: 5-1000 chars)
3. **Use HTTPS in production** (not just HTTP)
4. **Implement rate limiting** to prevent abuse
5. **Add authentication** for sensitive operations
6. **Log securely** without leaking private data
7. **Use environment variables** for all secrets

---

## 📞 Support

For issues:
1. Check http://localhost:8000/docs for interactive testing
2. Enable DEBUG logging
3. Check backend terminal for error messages
4. Verify .env configuration
5. Test FAISS index initialization

---

**Last Updated:** 2026-06-30
**Version:** 2.0 - Production Ready ✅
