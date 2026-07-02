from enum import Enum
from pydantic import BaseModel, Field
from typing import Optional


class Verdict(str, Enum):
    accepted = "accepted"
    rejected = "rejected"


class ChatResponse(BaseModel):
    question: str = Field(..., description="Question initiale soumise par l'utilisateur.")
    response: str = Field(..., description="Réponse textuelle renvoyée par l'agent.")
    movie_id: Optional[int] = Field(None, description="Identifiant du film trouvé, si disponible.")
    movie_title: Optional[str] = Field(None, description="Titre du film identifié, si disponible.")
    tool_action: Optional[str] = Field(None, description="Action ou outil utilisé pour enrichir la réponse.")
    tool_output: Optional[str] = Field(None, description="Sortie textuelle de l'outil exécuté.")
    verdict: Verdict = Field(..., description="Verdict du noeud d'évaluation du graphe.")
    success: bool = Field(..., description="Indicateur de succès de la requête.")
    detail: Optional[str] = Field(None, description="Informations complémentaires sur le résultat.")
