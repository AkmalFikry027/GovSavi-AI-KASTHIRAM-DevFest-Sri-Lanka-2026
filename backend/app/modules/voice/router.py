from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.core.config import get_settings
from app.modules.assistant.router import get_provider
from app.modules.assistant.providers.gemini import GeminiProvider, ProviderUnavailable
from .audio_validator import validate_audio

router = APIRouter(prefix="/api/v1/voice", tags=["voice"])
ALLOWED_MIME = {"audio/wav", "audio/x-wav", "audio/mpeg", "audio/mp4", "audio/webm", "audio/ogg"}


@router.post("/recording")
async def recording(file: UploadFile = File(...), provider: GeminiProvider = Depends(get_provider)) -> dict[str, str]:
    settings = get_settings()
    if not settings.enable_voice:
        raise HTTPException(status_code=404, detail="Voice is disabled")
    if file.content_type not in ALLOWED_MIME:
        raise HTTPException(status_code=415, detail="Unsupported audio format")
    audio = await file.read(settings.max_audio_size_mb * 1024 * 1024 + 1)
    if not audio or len(audio) > settings.max_audio_size_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Recording is empty or too large")
    validate_audio(audio, file.content_type, settings.max_audio_seconds)
    try:
        transcript = await provider.transcribe(audio, file.content_type)
    except ProviderUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if not transcript:
        raise HTTPException(status_code=422, detail="No speech detected; try recording again or type your request")
    return {"transcript": transcript, "status": "confirmation_required"}
