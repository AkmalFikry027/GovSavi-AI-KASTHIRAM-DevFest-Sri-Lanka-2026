"""Synthetic WAV validation boundary tests."""

import wave
from io import BytesIO

import pytest

from app.modules.voice.audio_validator import InvalidAudioError, validate_wav


def _wav(*, frames: int = 8000, rate: int = 8000, channels: int = 1) -> bytes:
    stream = BytesIO()
    with wave.open(stream, "wb") as output:
        output.setnchannels(channels)
        output.setsampwidth(2)
        output.setframerate(rate)
        output.writeframes(b"\x00\x00" * frames * channels)
    return stream.getvalue()


def test_accepts_bounded_synthetic_wav() -> None:
    validate_wav(_wav(), max_duration_seconds=1)


@pytest.mark.parametrize(
    "data, duration",
    [(b"not audio", 1), (_wav(frames=16001), 2), (_wav(rate=4000), 2)],
)
def test_rejects_invalid_or_overlong_wav(data: bytes, duration: int) -> None:
    with pytest.raises(InvalidAudioError):
        validate_wav(data, max_duration_seconds=duration)
