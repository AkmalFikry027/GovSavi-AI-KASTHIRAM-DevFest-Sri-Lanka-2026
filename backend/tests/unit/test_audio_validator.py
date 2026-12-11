"""Keep WAV validation tests aligned with the strict upload validator."""

import io
import wave

import pytest

from app.modules.voice.audio_validator import InvalidAudioError, validate_wav


def make_wav(seconds: int = 1) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(8000)
        wav.writeframes(b"\x00\x00" * 8000 * seconds)
    return out.getvalue()


def test_valid_wav_and_duration() -> None:
    validate_wav(make_wav(), max_duration_seconds=30)
    with pytest.raises(InvalidAudioError):
        validate_wav(make_wav(2), max_duration_seconds=1)


def test_rejects_claimed_wav_without_header() -> None:
    with pytest.raises(InvalidAudioError):
        validate_wav(b"not audio", max_duration_seconds=30)
