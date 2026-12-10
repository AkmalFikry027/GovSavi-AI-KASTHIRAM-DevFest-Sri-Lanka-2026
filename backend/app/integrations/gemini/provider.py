"""Lazy Google GenAI client creation for API-key and Vertex AI authentication."""

from __future__ import annotations

from collections.abc import Callable
from threading import Lock
from typing import TYPE_CHECKING, cast

from starlette.requests import Request

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError
from app.integrations.google_credentials import load_google_credentials

if TYPE_CHECKING:
    from google.genai import Client as GeminiClient


class GeminiProvider:
    """Own a lazy Gemini client and its configured model for one dependency lifetime."""

    def __init__(
        self,
        settings: Settings,
        *,
        client_factory: Callable[..., GeminiClient] | None = None,
        credentials_factory: Callable[[Settings], object] | None = None,
    ) -> None:
        self._settings = settings
        self._client_factory = client_factory
        self._credentials_factory = credentials_factory or load_google_credentials
        self._client: GeminiClient | None = None
        self._client_lock = Lock()

    @property
    def model(self) -> str:
        """Return the configured model or fail safely when it is missing."""
        if not self._settings.gemini_model:
            raise ServiceUnavailableError()
        return self._settings.gemini_model

    def get_client(self) -> GeminiClient:
        """Create a client only when requested; tests are never allowed to use live Gemini."""
        with self._client_lock:
            if self._client is not None:
                return self._client
            if self._settings.app_env == "testing":
                raise ServiceUnavailableError()
            _ = self.model

            try:
                if self._settings.gemini_auth_mode == "api_key":
                    api_key = self._settings.gemini_api_key
                    if api_key is None:
                        raise ServiceUnavailableError()
                    client_options: dict[str, object] = {
                        "vertexai": False,
                        "api_key": api_key.get_secret_value(),
                    }
                else:
                    project_id = self._settings.google_cloud_project
                    location = self._settings.google_cloud_location
                    if not project_id or not location:
                        raise ServiceUnavailableError()
                    client_options = {
                        "vertexai": True,
                        "project": project_id,
                        "location": location,
                        "credentials": self._credentials_factory(self._settings),
                    }
                client_factory = self._client_factory or _default_client_factory()
                self._client = client_factory(**client_options)
                return self._client
            except ServiceUnavailableError:
                raise
            except Exception:
                raise ServiceUnavailableError() from None

    async def transcribe_audio(self, audio: bytes) -> str:
        """Transcribe consented audio through the app-scoped, lazy Gemini client."""
        if self._settings.app_env == "testing":
            raise ServiceUnavailableError()
        try:
            import asyncio

            from google.genai import types

            client = await asyncio.to_thread(self.get_client)
            response = await client.aio.models.generate_content(
                model=self.model,
                contents=[
                    "Transcribe the supplied audio verbatim. Return only the transcript.",
                    types.Part.from_bytes(data=audio, mime_type="audio/wav"),
                ],
                config={"max_output_tokens": 1000},
            )
            transcript = getattr(response, "text", None)
            if not isinstance(transcript, str) or not transcript.strip():
                raise ServiceUnavailableError()
            return transcript.strip()
        except ServiceUnavailableError:
            raise
        except Exception:
            raise ServiceUnavailableError() from None

    def close(self) -> None:
        """Close the provider-owned SDK client once, if it was initialized."""
        with self._client_lock:
            client = self._client
            self._client = None
            if client is not None:
                try:
                    client.close()
                except Exception:
                    raise ServiceUnavailableError() from None


def _default_client_factory() -> Callable[..., GeminiClient]:
    try:
        from google.genai import Client
    except Exception:
        raise ServiceUnavailableError() from None
    return cast(Callable[..., GeminiClient], Client)


def get_gemini_provider(
    request: Request,
) -> GeminiProvider:
    """Return the app-scoped lazy provider; its client closes during app shutdown."""
    provider = getattr(request.app.state, "gemini_provider", None)
    if not isinstance(provider, GeminiProvider):
        raise ServiceUnavailableError()
    return provider
