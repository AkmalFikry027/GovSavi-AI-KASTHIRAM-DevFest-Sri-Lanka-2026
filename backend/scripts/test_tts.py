"""Opt-in paid TTS smoke check using fictional, non-sensitive phrases."""
import argparse
import asyncio
import io
import wave
from pathlib import Path

from app.core.config import get_settings
from app.modules.assistant.providers.gemini import GeminiProvider, ProviderUnavailable


PHRASES = {
    "en": "Welcome to the GovSavi practice service.",
    "si": "ගොව්සවි පුහුණු සේවාවට සාදරයෙන් පිළිගනිමු.",
    "ta": "கோவ்சவி பயிற்சி சேவைக்கு வரவேற்கிறோம்.",
}


async def main() -> None:
    parser = argparse.ArgumentParser(description="Generate and validate one synthetic WAV response")
    parser.add_argument("--locale", choices=tuple(PHRASES), required=True)
    parser.add_argument("--output", type=Path, help="Optional WAV path for a listening check")
    args = parser.parse_args()
    settings = get_settings()
    if not settings.gemini_api_key:
        raise SystemExit("Set GEMINI_API_KEY in backend/.env")
    try:
        audio = await GeminiProvider(settings).synthesize_speech(PHRASES[args.locale], args.locale)
    except ProviderUnavailable as exc:
        raise SystemExit(f"{args.locale} TTS FAILED: {exc}") from None
    with wave.open(io.BytesIO(audio), "rb") as wav:
        duration = wav.getnframes() / wav.getframerate()
        print(f"{args.locale} TTS WAV valid; {duration:.2f}s; {wav.getframerate()}Hz; {wav.getnchannels()} channel(s)")
    if args.output:
        args.output.write_bytes(audio)
        print(f"Saved synthetic speech to {args.output}")
    print("Audio format passed. Pronunciation and intelligibility still require a human listening check.")


if __name__ == "__main__":
    asyncio.run(main())
