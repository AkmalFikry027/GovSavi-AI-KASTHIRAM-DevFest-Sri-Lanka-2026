"""Strict validation for bounded, synthetic-development WAV uploads."""

import wave
from io import BytesIO


class InvalidAudioError(ValueError):
    """Raised when uploaded audio is not a supported bounded WAV recording."""


def validate_wav(data: bytes, *, max_duration_seconds: int) -> None:
    """Validate the container and duration before any provider receives audio bytes."""
    if not data or not data.startswith(b"RIFF") or data[8:12] != b"WAVE":
        raise InvalidAudioError
    try:
        with wave.open(BytesIO(data), "rb") as audio:
            if (
                audio.getcomptype() != "NONE"
                or audio.getnchannels() not in {1, 2}
                or audio.getsampwidth() != 2
                or audio.getframerate() < 8000
                or audio.getframerate() > 48000
                or audio.getnframes() <= 0
                or audio.getnframes() / audio.getframerate() > max_duration_seconds
            ):
                raise InvalidAudioError
    except (wave.Error, EOFError, OSError):
        raise InvalidAudioError from None
