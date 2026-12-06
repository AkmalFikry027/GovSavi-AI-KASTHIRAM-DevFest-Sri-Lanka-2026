"""Opt-in connectivity smoke test; run from backend with GEMINI_API_KEY set."""
import asyncio
import os

from app.core.config import get_settings
from app.modules.assistant.providers.gemini import GeminiProvider


async def main() -> None:
    if not os.getenv("GEMINI_API_KEY"):
        raise SystemExit("Set GEMINI_API_KEY before running this paid integration test")
    provider = GeminiProvider(get_settings())
    for locale, message in (
        ("en", "I need a passport"),
        ("si", "මට විදේශ ගමන් බලපත්‍රයක් අවශ්‍යයි"),
        ("ta", "எனக்கு கடவுச்சீட்டு வேண்டும்"),
    ):
        decision = await provider.classify(message, locale)
        print(locale, decision.intent, decision.service_id)


if __name__ == "__main__":
    asyncio.run(main())
