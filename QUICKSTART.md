# 🚀 QUICKSTART - HorRAGor BOT Partie 2

Lancez HorRAGor BOT en 5 minutes! 👻

---

## ⚡ Installation Rapide

### 1️⃣ Clone & Setup

```bash
# Clone the repository
git clone <repo_url>
cd HorRAGor-BOT-Partie-2

# Create virtual environment
python -m venv venv
source venv/bin/activate  # ou `venv\Scripts\activate` sur Windows

# Install dependencies
pip install -r requirements.txt
```

### 2️⃣ Configuration .env

```bash
# Copy template
cp .env.example .env

# Edit .env with your keys (minimum):
# - OPENAI_API_KEY (or leave empty for HuggingFace)
# - SUPABASE_URL and SUPABASE_KEY
```

### 3️⃣ Initialize FAISS Index

```bash
python -c "from backend.services.faiss_service import initialize_faiss_index; print('✅ FAISS Index initialized')"
```

---

## 🎮 Run the Application

### Terminal 1: Backend API

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

**Output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

✅ API available at: **http://localhost:8000**
✅ Docs at: **http://localhost:8000/docs** (Swagger UI)

### Terminal 2: Frontend Streamlit

```bash
cd frontend
streamlit run app.py
```

**Output:**
```
You can now view your Streamlit app in your browser.
Local URL: http://localhost:8501
```

✅ Frontend available at: **http://localhost:8501**

---

## 💬 Test the Agent

### Via Streamlit UI (Easiest)

1. Open http://localhost:8501
2. Type in chat box: **"Parle-moi du film The Shining"**
3. Wait for ghost 👻 to think...
4. See response with details!

### Via API Directly

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "Qui a réalisé Hereditary?"}'
```

**Response Example:**
```json
{
  "question": "Qui a réalisé Hereditary?",
  "response": "Hereditary est un chef-d'œuvre horrifique...",
  "movie_id": 456,
  "movie_title": "Hereditary",
  "verdict": "accepted",
  "success": true
}
```

---

## 🛠️ Troubleshooting

### Issue: `ModuleNotFoundError: No module named 'backend'`

**Fix:**
```bash
# Ensure you're in the project root
cd HorRAGor-BOT-Partie-2
python -c "import sys; print(sys.path)"
```

### Issue: FAISS Index Not Initialized

**Fix:**
```bash
python -c "from backend.services.faiss_service import initialize_faiss_index; initialize_faiss_index(); print('✅ Done')"
```

### Issue: Supabase Connection Error

**Fix:**
```bash
# Verify .env variables
grep SUPABASE .env

# Test connection
python -c "from backend.services.supabase_service import get_supabase_client; print(get_supabase_client())"
```

### Issue: OpenAI API Key Invalid

**Fix:**
```bash
# Use HuggingFace instead - edit .env
LLM_MODEL=distilgpt2
OPENAI_API_KEY=  # Leave empty

# Restart backend
# (Uvicorn should be in reload mode)
```

---

## 📊 Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│  Streamlit Frontend (http://localhost:8501)             │
│  - Chat UI with history                                 │
│  - Multi-conversation support                           │
└──────────────────┬──────────────────────────────────────┘
                   │ HTTP POST /chat
                   ▼
┌─────────────────────────────────────────────────────────┐
│  FastAPI Backend (http://localhost:8000)                │
│  - ChatRequest validation                               │
│  - Routes to Graph                                      │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────┐
│  LangGraph Agent (4 nodes)                              │
│  1. Metadata Node → FAISS search                        │
│  2. Tool Dispatcher → Select & execute                  │
│  3. LLM Node → Generate response                        │
│  4. Judge Node → Validate & verdict                     │
└──────────────────┬──────────────────────────────────────┘
                   │
        ┌──────────┼──────────┬──────────┐
        ▼          ▼          ▼          ▼
    ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
    │ FAISS  │ │ Tools  │ │  LLM   │ │   DB   │
    │ Index  │ │(6+)    │ │Service │ │Supabase│
    └────────┘ └────────┘ └────────┘ └────────┘
```

---

## 📚 Key Commands

```bash
# Run tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=backend

# Format code
black backend/ frontend/

# Lint
flake8 backend/ frontend/

# Type checking
mypy backend/

# Run Prefect DAG
curl -X POST http://localhost:8000/orchestrate \
  -H "Content-Type: application/json" \
  -d '{"run_name": "horragor_pipeline"}'
```

---

## 🎯 Example Prompts

Try these questions in the chat:

```
"Qui a réalisé The Ring?"
"Parle-moi du film Hereditary"
"Films similaires à It?"
"Quel âge a The Shining?"
"Chances de survie dans The Conjuring?"
"Synopsis de Insidious"
```

---

## 🔒 Important: Security

⚠️ **Never commit .env file!** It's in .gitignore

✅ Use .env.example as template
✅ All secrets stay in .env
✅ API keys never in code/frontend

---

## 📖 Full Documentation

For complete documentation, see:
- 📋 **[IMPLEMENTATION_GUIDE.md](IMPLEMENTATION_GUIDE.md)** - Detailed architecture
- 📝 **[CHANGELOG.md](CHANGELOG.md)** - All changes made
- 🎬 **[README.md](README.md)** - Project overview

---

## ✨ Next Steps

1. ✅ Run backend and frontend
2. ✅ Test with sample questions
3. ✅ Explore Tools & Graph
4. ✅ Configure real Supabase/OpenAI
5. 📊 Deploy to production!

---

## 🆘 Need Help?

```bash
# Check API status
curl http://localhost:8000/docs

# Check Streamlit logs
# (displayed in terminal where you ran streamlit run)

# Debug mode
LOGLEVEL=DEBUG python -m uvicorn backend.main:app --reload

# Check Python version (need ≥3.10)
python --version
```

---

**Happy HorRAGor-ing! 👻🎬**
