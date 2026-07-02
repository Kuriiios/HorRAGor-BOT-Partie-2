import logging
import os
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
load_dotenv()

try:
    import openai
except ImportError:  # pragma: no cover
    openai = None

from transformers import Pipeline, pipeline

logger = logging.getLogger(__name__)
LLM_MODEL = os.getenv("LLM_MODEL", "gpt2")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")

_llm_service = None


def get_llm_service() -> "LLMService":
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service


class LLMService:
    def __init__(self) -> None:
        self.use_openai = bool(OPENAI_API_KEY and openai is not None)
        self.model_name = LLM_MODEL
        self._pipeline: Optional[Pipeline] = None

    def _ensure_pipeline(self) -> None:
        if self._pipeline is None:
            try:
                self._pipeline = pipeline(
                    "text-generation",
                    model=self.model_name,
                    device=-1,
                    max_new_tokens=256,
                    return_full_text=False,
                )
            except Exception as exc:
                logger.warning(
                    "Pipeline text-generation non supportée pour le modèle %s : %s. Basculage vers gpt2.",
                    self.model_name,
                    exc,
                )
                self.model_name = "gpt2"
                self._pipeline = pipeline(
                    "text-generation",
                    model=self.model_name,
                    device=-1,
                    max_new_tokens=256,
                    return_full_text=False,
                )

    def generate_text(self, prompt: str, max_tokens: int = 180) -> str:
        if self.use_openai:
            openai.api_key = OPENAI_API_KEY
            completion = openai.ChatCompletion.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "Tu es un assistant expert en films d'horreur."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                max_tokens=max_tokens,
            )
            return completion.choices[0].message.content.strip()

        self._ensure_pipeline()
        result = self._pipeline(prompt, max_new_tokens=max_tokens, do_sample=False)
        generated = result[0]["generated_text"] if isinstance(result, list) else result
        return str(generated).strip()

    def choose_tool(
        self,
        question: str,
        state: Dict[str, Any],
        tools: List[Dict[str, Any]],
    ) -> Optional[str]:
        prompt = (
            "Tu es un agent cinéma expert. Choisis le seul outil le plus adapté "
            "pour répondre à la question de l'utilisateur à partir des données disponibles.\n"
            f"Question : {question}\n"
            "Outils disponibles :\n"
            + "\n".join(
                f"- {tool['name']}: {tool['description']}" for tool in tools
            )
            + "\nRéponds uniquement par le nom de l'outil ou NONE si aucun outil n'est nécessaire."
        )
        choice = self.generate_text(prompt, max_tokens=64)
        return self._parse_tool_choice(choice, [tool["name"] for tool in tools])

    def synthesize_response(
        self,
        question: str,
        state: Dict[str, Any],
    ) -> str:
        tool_action = state.get("tool_action")
        tool_output = state.get("tool_output")
        movie_title = state.get("movie_title") or "film inconnu"
        movie_year = state.get("movie_year")
        movie_genre = state.get("movie_genre")
        director = state.get("movie_director")
        base_answer = state.get("response", "")

        context_parts = [
            f"Titre du film : {movie_title}",
            f"Année : {movie_year}" if movie_year else None,
            f"Genre : {movie_genre}" if movie_genre else None,
            f"Réalisateur : {director}" if director else None,
        ]
        context = "\n".join(part for part in context_parts if part)

        prompt = (
            "Tu es un assistant IA expert en films d'horreur. "
            "Réponds en français de manière claire et structurée. "
            "Si l'utilisateur demande un résumé ou un synopsis, fournis une réponse condensée en 3 phrases maximum.\n"
            f"Question : {question}\n"
            f"Contexte film :\n{context}\n"
            f"Informations brutes connues :\n{base_answer}\n"
        )

        if tool_action and tool_output:
            prompt += (
                f"Outil utilisé : {tool_action}\n"
                f"Résultat de l'outil : {tool_output}\n"
            )

        prompt += (
            "Ne fais aucune invention ni supposition non fondée. "
            "Si une information manque, indique clairement que la donnée n'est pas disponible. "
            "Ne réponds que sur le film demandé et reste centré sur l'intrigue et les faits du film."
        )

        return self.generate_text(prompt, max_tokens=220)

    @staticmethod
    def _parse_tool_choice(choice_text: str, tool_names: List[str]) -> Optional[str]:
        normalized = choice_text.lower()
        for tool_name in tool_names:
            if tool_name.lower() in normalized:
                return tool_name
        if any(token in normalized for token in ["none", "aucun", "pas d'outil"]):
            return None
        return None
