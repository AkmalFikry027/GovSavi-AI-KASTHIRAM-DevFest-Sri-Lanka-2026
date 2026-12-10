"""Opt-in synthetic connectivity check for the canonical GovAI provider."""

import argparse
import asyncio

from app.core.config import get_settings
from app.integrations.gemini.provider import GeminiProvider
from app.modules.assistant.provider import GeminiGenerationProvider, ProviderUnavailableError


async def main() -> None:
    parser = argparse.ArgumentParser(description="Send one synthetic prompt to Gemini")
    parser.add_argument("--locale", choices=("en", "si", "ta"), default="en")
    args = parser.parse_args()
    settings = get_settings()
    if not settings.ai_provider_enabled:
        raise SystemExit("Set AI_PROVIDER_ENABLED=true for this opt-in paid smoke check")
    provider = GeminiProvider(settings)
    try:
        prompt = f"Return a short greeting in {args.locale}. Use no citizen data."
        result = await GeminiGenerationProvider(settings, provider).generate(prompt)
        print(args.locale, "Gemini response received" if result.strip() else "No response")
    except ProviderUnavailableError:
        raise SystemExit("Gemini is temporarily unavailable") from None
    finally:
        provider.close()


if __name__ == "__main__":
    asyncio.run(main())
