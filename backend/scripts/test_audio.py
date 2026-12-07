"""Opt-in paid transcription check for a user-provided consented or synthetic recording."""
import argparse
import asyncio
from pathlib import Path

from app.core.config import get_settings
from app.modules.assistant.providers.gemini import GeminiProvider, ProviderUnavailable
from app.modules.voice.audio_validator import validate_audio


MIME_BY_SUFFIX = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".m4a": "audio/mp4",
                  ".mp4": "audio/mp4", ".webm": "audio/webm", ".ogg": "audio/ogg"}


async def main() -> None:
    parser = argparse.ArgumentParser(description="Transcribe one recording without storing its contents")
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    settings = get_settings()
    if not settings.gemini_api_key:
        raise SystemExit("Set GEMINI_API_KEY in backend/.env")
    mime = MIME_BY_SUFFIX.get(args.path.suffix.lower())
    if mime is None or not args.path.is_file():
        raise SystemExit("Provide an existing WAV, MP3, M4A, MP4, WebM, or Ogg file")
    if args.path.stat().st_size > settings.max_audio_size_mb * 1024 * 1024:
        raise SystemExit("Recording exceeds configured upload size")
    audio = args.path.read_bytes()
    validate_audio(audio, mime, settings.max_audio_seconds)
    try:
        transcript = await GeminiProvider(settings).transcribe(audio, mime)
    except ProviderUnavailable as exc:
        raise SystemExit(f"Transcription FAILED: {exc}") from None
    print("Transcript (confirm or correct before assistant use):", transcript or "[no speech detected]")


if __name__ == "__main__":
    asyncio.run(main())
