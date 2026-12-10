"""Opt-in local transcription check for consented or synthetic WAV audio."""

import argparse
import asyncio
from pathlib import Path

from app.core.config import get_settings
from app.core.exceptions import ServiceUnavailableError
from app.integrations.gemini.provider import GeminiProvider
from app.modules.privacy.ai_input import inspect_ai_question
from app.modules.voice.audio_validator import InvalidAudioError, validate_wav
from app.shared.schemas.domain import SupportedLanguage


async def main() -> None:
    parser = argparse.ArgumentParser(description="Transcribe one bounded WAV recording")
    parser.add_argument("path", type=Path)
    parser.add_argument("--consent", action="store_true", help="Confirm external audio processing")
    parser.add_argument("--locale", choices=("en", "si", "ta"), default="en")
    args = parser.parse_args()
    settings = get_settings()
    if not args.consent:
        raise SystemExit("Add --consent only for synthetic or explicitly consented audio")
    if not settings.voice_input_enabled or not settings.ai_provider_enabled:
        raise SystemExit("Enable VOICE_INPUT_ENABLED and AI_PROVIDER_ENABLED first")
    if args.path.suffix.lower() != ".wav" or not args.path.is_file():
        raise SystemExit("Provide an existing uncompressed WAV file")
    if args.path.stat().st_size > settings.voice_max_upload_size_mb * 1024 * 1024:
        raise SystemExit("Recording exceeds the configured size limit")
    audio = args.path.read_bytes()
    try:
        validate_wav(audio, max_duration_seconds=settings.voice_max_duration_seconds)
    except InvalidAudioError:
        raise SystemExit("Recording format or duration is invalid") from None
    provider = GeminiProvider(settings)
    try:
        transcript = await provider.transcribe_audio(audio)
        checked = inspect_ai_question(
            transcript,
            maximum_length=min(2000, settings.ai_max_question_length),
            language=SupportedLanguage(args.locale),
        )
        if not checked.allowed:
            raise SystemExit("Transcript contains information that cannot be processed")
        print("Review and confirm transcript:", checked.normalized_question)
    except ServiceUnavailableError:
        raise SystemExit("Transcription is temporarily unavailable") from None
    finally:
        provider.close()


if __name__ == "__main__":
    asyncio.run(main())
