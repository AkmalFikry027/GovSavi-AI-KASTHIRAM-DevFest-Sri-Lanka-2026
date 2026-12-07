import asyncio
from types import SimpleNamespace

from google.genai.errors import ClientError, ServerError

from app.core.config import Settings
from app.modules.assistant.providers.gemini import GeminiProvider, ProviderUnavailable


def test_503_uses_fallback_model():
    provider = GeminiProvider.__new__(GeminiProvider)
    provider.settings = Settings(gemini_api_key="test-only", ai_max_retries=0)
    calls = []

    async def generate_content(*, model, contents, config):
        calls.append(model)
        if len(calls) == 1:
            raise ServerError(503, {"error": {"status": "UNAVAILABLE", "message": "busy"}})
        return SimpleNamespace(text='{"intent":"start_application","service_id":"PASSPORT"}')

    provider.client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
    result = asyncio.run(provider.classify("passport", "en"))
    assert result.service_id == "PASSPORT"
    assert calls == ["gemini-4-hydrogen", "gemini-4-neon"]


def test_402_is_billing_error_without_fallback():
    provider = GeminiProvider.__new__(GeminiProvider)
    provider.settings = Settings(gemini_api_key="test-only", ai_max_retries=0)
    calls = []

    async def generate_content(*, model, contents, config):
        calls.append(model)
        raise ClientError(402, {"error": {"status": "RESOURCE_EXHAUSTED", "message": "credits depleted"}})

    provider.client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
    try:
        asyncio.run(provider.classify("passport", "en"))
    except ProviderUnavailable as exc:
        assert "billing credits" in str(exc)
    else:
        raise AssertionError("Expected billing error")
    assert calls == ["gemini-4-hydrogen"]
