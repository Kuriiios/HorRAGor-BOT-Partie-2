import os
import asyncio
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from supabase import create_client, Client

# Import des schémas Pydantic définis ci-dessus
from backend.api_schemas import ChatRequest, ChatResponse, JudgeVerdict

# Initialisation de FastAPI avec une touche HorRAGor
app = FastAPI(
    title="🩸 HorRAGor BOT Backend API",
    description="API REST asynchrone orchestrant LangGraph, Supabase et le Juge.",
    version="1.0.0"
)

# Configuration CORS pour autoriser Streamlit à communiquer avec l'API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # À restreindre en production (ex: ["http://localhost:8501"])
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==============================================================================
# ENCAPSULATION STRICTE DES ACCÈS SUPABASE & ENVIRONNEMENT
# ==============================================================================
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    # Dans Kedro, ces variables peuvent être chargées via les credentials du catalogue
    print("⚠️ Attention: Les variables d'environnement Supabase ne sont pas définies.")

# Le client Supabase reste confiné au Back-End
supabase_client: Client = create_client(SUPABASE_URL, SUPABASE_KEY) if (SUPABASE_URL and SUPABASE_KEY) else None


# ==============================================================================
# ENDPOINT DE CHAT UNIQUE
# ==============================================================================
@app.post(
    "/api/chat", 
    response_model=ChatResponse, 
    status_code=status.HTTP_200_OK,
    summary="Pilote le graphe d'agent et retourne le verdict du Juge"
)
async def process_chat_message(request: ChatRequest):
    """
    Cet endpoint asynchrone :
    1. Réceptionne la question.
    2. Initialise et exécute le graphe d'état LangGraph.
    3. Attend la validation finale du nœud 'Juge'.
    4. Retourne la réponse formatée et validée.
    """
    try:
        # ---- ÉTAPE 1 : Initialisation du graphe (Exemple d'intégration LangGraph) ----
        # Dans votre projet Kedro, vous pouvez importer votre workflow compilé :
        # from horragor.pipelines.langgraph_nodes import compiled_graph
        
        # Simulation d'un appel asynchrone au graphe (remplacez par l'invocation réelle)
        # inputs = {"question": request.question, "history": []}
        # graph_output = await compiled_graph.ainvoke(inputs)
        
        await asyncio.sleep(2) # Simulation de la réflexion (LLM + RAG Supabase + Juge)
        
        # ---- ÉTAPE 2 : Simulation des données reçues en fin de chaîne de graphe ----
        # Le nœud final "Juge" a peuplé l'état du graphe.
        fake_agent_response = "D'après les archives occultes, le RAG (Retrieval-Augmented Generation) insère des documents pertinents dans le contexte du LLM pour éviter les hallucinations."
        
        fake_juge_verdict = {
            "is_valid": True,
            "score": 9,
            "justification": "La réponse est techniquement exacte, utilise le contexte et respecte le ton mystique imposé."
        }

        # ---- ÉTAPE 3 : Validation Pydantic et construction de la réponse ----
        # On valide le verdict du juge via son modèle Pydantic
        verdict_valide = JudgeVerdict(**fake_juge_verdict)
        
        # On prépare la réponse globale qui sera sérialisée en JSON automatiquement
        return ChatResponse(
            response=fake_agent_response,
            verdict=verdict_valide,
            metadata={"engine": "LangGraph-v1", "database": "Supabase-Vector"}
        )

    except Exception as e:
        # En cas de crash du LLM, de Supabase ou de LangGraph, on lève une erreur HTTP propre
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur interne lors de l'exécution de l'agent : {str(e)}"
        )

# Événement de démarrage pour vérifier l'état de l'API
@app.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    return {"status": "healthy", "database_connected": supabase_client is not None}