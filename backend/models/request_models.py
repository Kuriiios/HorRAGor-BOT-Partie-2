from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(
        ..., 
        min_length=5, 
        max_length=1000,
        description="Question de l'utilisateur concernant les films d'horreur.",
    )
