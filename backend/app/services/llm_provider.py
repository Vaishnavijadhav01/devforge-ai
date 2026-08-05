"""
LLM provider abstraction.

DevForge is not tightly coupled to a single LLM vendor. Add a new provider by
subclassing LLMProvider and registering it in get_llm_provider().
"""
import json
import re
from abc import ABC, abstractmethod
from typing import Type, TypeVar

from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings

settings = get_settings()
T = TypeVar("T", bound=BaseModel)


class LLMProvider(ABC):
    @abstractmethod
    async def generate(self, system: str, prompt: str, max_tokens: int = 4096) -> str:
        ...

    async def structured_output(self, system: str, prompt: str, schema: Type[T], max_tokens: int = 4096) -> T:
        """Ask the model for JSON matching `schema` and parse/validate it."""
        schema_json = json.dumps(schema.model_json_schema(), indent=2)
        full_system = (
            f"{system}\n\n"
            "You must respond with ONLY a single valid JSON object, no markdown fences, "
            "no commentary, matching this JSON Schema exactly:\n"
            f"{schema_json}"
        )
        raw = await self.generate(full_system, prompt, max_tokens=max_tokens)
        cleaned = _strip_json_fences(raw)
        data = json.loads(cleaned)
        return schema.model_validate(data)


def _strip_json_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    # In case the model wrapped with extra prose, extract the outermost {...}
    if not text.startswith("{"):
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1:
            text = text[start:end + 1]
    return text


class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        import anthropic
        self.client = anthropic.AsyncAnthropic(api_key=api_key)
        self.model = model

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=20))
    async def generate(self, system: str, prompt: str, max_tokens: int = 4096) -> str:
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        parts = [block.text for block in response.content if block.type == "text"]
        return "\n".join(parts)


class MockProvider(LLMProvider):
    """Deterministic offline provider so the app runs end-to-end with no API key
    (used automatically when LLM_API_KEY is empty). Useful for local dev / demos."""

    async def generate(self, system: str, prompt: str, max_tokens: int = 4096) -> str:
        return "{}"


_provider_instance: LLMProvider | None = None


def get_llm_provider() -> LLMProvider:
    global _provider_instance
    if _provider_instance is not None:
        return _provider_instance

    if settings.LLM_PROVIDER == "anthropic" and settings.LLM_API_KEY:
        _provider_instance = AnthropicProvider(settings.LLM_API_KEY, settings.MODEL_NAME)
    else:
        _provider_instance = MockProvider()
    return _provider_instance
