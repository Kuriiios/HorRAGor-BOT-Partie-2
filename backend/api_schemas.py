from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class ChatRequest(BaseModel):
    """Structure de la requête entrante."""
    question: str = Field(..., description="La question posée par l'utilisateur au HorRAGor BOT")

class JudgeVerdict(BaseModel):
    """Structure du verdict du nœud d'évaluation (Juge)."""
    is_valid: bool = Field(..., description="Indique si la réponse de l'agent est validée par le juge")
    score: int = Field(..., ge=0, le=10, description="Note de pertinence attribuée par le juge de 0 à 10")
    justification: str = Field(..., description="Explication du verdict par le juge")

class ChatResponse(BaseModel):
    """Structure de la réponse sortante renvoyée au Front-End."""
    response: str = Field(..., description="Réponse finale générée et validée")
    verdict: JudgeVerdict = Field(..., description="Détails du verdict du Juge")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Données optionnelles de tracking/debug")