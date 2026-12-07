import io
import wave

from fastapi import HTTPException


SIGNATURES = {
    "audio/wav": lambda b: b.startswith(b"RIFF") and b[8:12] == b"WAVE",
    "audio/x-wav": lambda b: b.startswith(b"RIFF") and b[8:12] == b"WAVE",
    "audio/mpeg": lambda b: b.startswith(b"ID3") or b[:2] in {b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"},
    "audio/mp4": lambda b: b[4:8] == b"ftyp",
    "audio/webm": lambda b: b.startswith(b"\x1a\x45\xdf\xa3"),
    "audio/ogg": lambda b: b.startswith(b"OggS"),
}


def validate_audio(data: bytes, mime_type: str, max_seconds: int) -> None:
    signature = SIGNATURES.get(mime_type)
    if signature is None or not signature(data):
        raise HTTPException(status_code=415, detail="Unsupported or invalid audio format")
    if mime_type in {"audio/wav", "audio/x-wav"}:
        try:
            with wave.open(io.BytesIO(data)) as audio:
                if audio.getnframes() / audio.getframerate() > max_seconds:
                    raise HTTPException(status_code=413, detail="Recording is too long")
        except (wave.Error, ZeroDivisionError) as exc:
            raise HTTPException(status_code=415, detail="Invalid WAV recording") from exc
