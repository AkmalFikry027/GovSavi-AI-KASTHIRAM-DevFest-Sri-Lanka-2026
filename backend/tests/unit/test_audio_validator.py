import io
import wave

from fastapi import HTTPException

from app.modules.voice.audio_validator import validate_audio


def make_wav(seconds: int = 1) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(8000)
        wav.writeframes(b"\x00\x00" * 8000 * seconds)
    return out.getvalue()


def test_valid_wav_and_duration():
    validate_audio(make_wav(), "audio/wav", max_seconds=30)
    try:
        validate_audio(make_wav(2), "audio/wav", max_seconds=1)
    except HTTPException as exc:
        assert exc.status_code == 413
    else:
        raise AssertionError("Expected duration rejection")


def test_rejects_claimed_wav_without_header():
    try:
        validate_audio(b"not audio", "audio/wav", max_seconds=30)
    except HTTPException as exc:
        assert exc.status_code == 415
    else:
        raise AssertionError("Expected invalid-format rejection")
