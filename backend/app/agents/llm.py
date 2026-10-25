from typing import TypeVar
from pydantic import BaseModel
from app.core.config import get_settings
from app.retrieval.embeddings import ProviderConfigurationError

Model = TypeVar("Model", bound=BaseModel)

class StructuredLLM:
    """Server-side OpenAI client for validated, non-user-controlled model outputs."""
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.openai_api_key:
            raise ProviderConfigurationError("OPENAI_API_KEY is not configured.")
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise ProviderConfigurationError("OpenAI SDK is not installed.") from exc
        self.client = OpenAI(api_key=settings.openai_api_key, timeout=30.0, max_retries=2)
        self.model = settings.openai_chat_model

    def parse(self, system: str, user: str, schema: type[Model]) -> Model:
        response = self.client.responses.parse(
            model=self.model,
            input=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            text_format=schema,
        )
        if response.output_parsed is None:
            raise ValueError("Model returned no structured output.")
        return response.output_parsed
