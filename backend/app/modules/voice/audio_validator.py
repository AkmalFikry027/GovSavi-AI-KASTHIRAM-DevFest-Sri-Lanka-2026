import io
import wave

from fastapi import HTTPException


SIGNATURES = {
    "audio/wav": lambda b: b.startswith(b"RIFF") and b[8:12] == b"WAVE",
    "audio/x-wav": lambda b: b.startswith(b"RIFF") and b[8:12] == b"WAVE",
}


def validate_audio(data: bytes, mime_type: str, max_seconds: int) -> None:
    signature = SIGNATURES.get(mime_type)
    if signature is None or not signature(data):
        raise HTTPException(status_code=415, detail="Unsupported or invalid audio format")
    try:
        with wave.open(io.BytesIO(data)) as audio:
            if audio.getcomptype() != "NONE" or audio.getnframes() == 0:
                raise HTTPException(status_code=415, detail="Invalid WAV recording")
            if audio.getnframes() / audio.getframerate() > max_seconds:
                raise HTTPException(status_code=413, detail="Recording is too long")
    except (wave.Error, ZeroDivisionError, EOFError) as exc:
        raise HTTPException(status_code=415, detail="Invalid WAV recording") from exc
