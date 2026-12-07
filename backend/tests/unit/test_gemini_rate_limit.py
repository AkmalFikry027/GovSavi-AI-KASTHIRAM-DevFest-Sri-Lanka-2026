import asyncio
from types import SimpleNamespace

from google.genai.errors import ClientError

from app.core.config import Settings
from app.modules.assistant.providers.gemini import GeminiProvider, ProviderUnavailable


def test_429_reports_quota_without_fallback():
    provider = GeminiProvider.__new__(GeminiProvider)
    provider.settings = Settings(gemini_api_key="test-only", ai_max_retries=0)
    calls = []

    async def generate_content(*, model, contents, config):
        calls.append(model)
        raise ClientError(429, {"error": {"status": "RESOURCE_EXHAUSTED", "message": "rate limit"}})

    provider.client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))
    try:
        asyncio.run(provider.classify("passport", "ta"))
    except ProviderUnavailable as exc:
        assert "rate limit or quota" in str(exc)
    else:
        raise AssertionError("Expected rate limit error")
    assert calls == ["gemini-4-hydrogen"]
