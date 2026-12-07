"""Opt-in connectivity smoke test; run from backend with GEMINI_API_KEY set."""
import asyncio
import argparse

from app.core.config import get_settings
from app.modules.assistant.providers.gemini import GeminiProvider, ProviderUnavailable


async def main() -> None:
    parser = argparse.ArgumentParser(description="Opt-in Gemini text classification smoke check")
    parser.add_argument("--locale", choices=("en", "si", "ta"),
                        help="Run one language only to avoid unnecessary API requests")
    args = parser.parse_args()
    settings = get_settings()
    if not settings.gemini_api_key:
        raise SystemExit("Set GEMINI_API_KEY in backend/.env before running this paid integration test")
    provider = GeminiProvider(settings)
    failed = False
    for locale, message in (
        ("en", "I need a passport"),
        ("si", "මට විදේශ ගමන් බලපත්‍රයක් අවශ්‍යයි"),
        ("ta", "எனக்கு கடவுச்சீட்டு வேண்டும்"),
    ):
        if args.locale and locale != args.locale:
            continue
        try:
            decision = await provider.classify(message, locale)
            print(locale, decision.intent, decision.service_id)
        except ProviderUnavailable as exc:
            failed = True
            cause = exc.__cause__
            code = getattr(cause, "code", None)
            detail = f" (HTTP {code})" if code is not None else f" ({type(cause).__name__})" if cause else ""
            print(locale, "FAILED", str(exc) + detail)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
