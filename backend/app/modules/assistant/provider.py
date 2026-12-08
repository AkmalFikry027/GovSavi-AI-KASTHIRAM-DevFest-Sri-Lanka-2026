"""Narrow async generation interface and lazy Gemini implementation."""

import asyncio
from typing import Protocol, runtime_checkable

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError
from app.integrations.gemini.provider import GeminiProvider


class ProviderUnavailableError(RuntimeError):
    """Safe provider failure without exception details."""

    def __init__(self) -> None:
        super().__init__("The answer provider is unavailable")


class TransientProviderError(ProviderUnavailableError):
    """A provider failure explicitly classified as transient and safe to retry once."""


@runtime_checkable
class GenerationProvider(Protocol):
    async def generate(self, prompt: str) -> str: ...


class GeminiGenerationProvider:
    """Call configured Gemini through the existing lazy provider; no tools are enabled."""

    def __init__(self, settings: Settings, gemini: GeminiProvider) -> None:
        self._settings = settings
        self._gemini = gemini

    async def generate(self, prompt: str) -> str:
        if not self._settings.ai_provider_enabled:
            raise ProviderUnavailableError()
        try:
            client = await asyncio.to_thread(self._gemini.get_client)
            response = await client.aio.models.generate_content(
                model=self._gemini.model,
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                    "max_output_tokens": min(
                        2000,
                        max(1, self._settings.ai_max_answer_length // 2),
                    ),
                },
            )
            text = getattr(response, "text", None)
            if not isinstance(text, str):
                raise ProviderUnavailableError()
            return text
        except ProviderUnavailableError:
            raise
        except ServiceUnavailableError:
            raise ProviderUnavailableError() from None
        except Exception as error:
            status = getattr(error, "status_code", None)
            if status in {429, 500, 502, 503, 504}:
                raise TransientProviderError() from None
            raise ProviderUnavailableError() from None
