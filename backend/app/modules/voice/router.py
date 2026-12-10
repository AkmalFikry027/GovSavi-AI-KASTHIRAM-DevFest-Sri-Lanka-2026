"""Authenticated, consent-gated WAV transcription with deployment guards."""

from collections import deque
from hashlib import sha256
from threading import Lock
from time import monotonic
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from app.core.config import Settings, get_settings
from app.core.exceptions import (
    InvalidRequestError,
    PayloadTooLargeError,
    PermissionDeniedError,
    RateLimitExceededError,
    ServiceUnavailableError,
)
from app.db import FirestoreClientProvider, get_firestore_provider
from app.integrations.gemini.provider import GeminiProvider, get_gemini_provider
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.privacy.ai_input import inspect_ai_question
from app.modules.voice.audio_validator import InvalidAudioError, validate_wav
from app.modules.voice.shared_rate_limit import limit_voice_requests
from app.shared.dependencies.authentication import required_authentication
from app.shared.schemas.domain import SupportedLanguage

router = APIRouter(prefix="/voice", tags=["voice"])
_WINDOW_SECONDS = 60.0
_MAX_REQUESTS_PER_WINDOW = 5
_REQUESTS: dict[str, deque[float]] = {}
_REQUESTS_LOCK = Lock()


class TranscriptionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    transcript: str = Field(min_length=1, max_length=2000, repr=False)
    language: SupportedLanguage
    confirmation_required: bool = True
    audio_sent_to_external_provider: bool = True


def _limit_requests(principal: AuthenticatedPrincipal) -> None:
    key = sha256(principal.firebase_uid.encode("utf-8")).hexdigest()
    now = monotonic()
    with _REQUESTS_LOCK:
        for stale_key, stale_timestamps in tuple(_REQUESTS.items()):
            while stale_timestamps and now - stale_timestamps[0] >= _WINDOW_SECONDS:
                stale_timestamps.popleft()
            if not stale_timestamps:
                del _REQUESTS[stale_key]
        timestamps = _REQUESTS.setdefault(key, deque())
        if len(timestamps) >= _MAX_REQUESTS_PER_WINDOW:
            raise RateLimitExceededError(retry_after_seconds=60)
        timestamps.append(now)


@router.post("/transcriptions", response_model=TranscriptionResponse)
async def transcribe_recording(
    principal: Annotated[AuthenticatedPrincipal, Depends(required_authentication)],
    settings: Annotated[Settings, Depends(get_settings)],
    gemini: Annotated[GeminiProvider, Depends(get_gemini_provider)],
    firestore: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
    file: Annotated[UploadFile, File()],
    consent_to_google_processing: Annotated[bool, Form()] = False,
    language: Annotated[SupportedLanguage, Form()] = SupportedLanguage.ENGLISH,
) -> TranscriptionResponse:
    """Return a transcript only after auth, explicit external-processing consent and validation."""
    try:
        if not settings.voice_input_enabled or not settings.ai_provider_enabled:
            raise ServiceUnavailableError()
        if not consent_to_google_processing:
            raise PermissionDeniedError("Explicit consent to external audio processing is required")
        if file.content_type not in {"audio/wav", "audio/x-wav"}:
            raise InvalidRequestError("Only WAV audio is accepted")

        if settings.voice_rate_limit_backend == "firestore":
            await limit_voice_requests(firestore, principal.firebase_uid)
        else:
            _limit_requests(principal)
        audio = await file.read(settings.voice_max_upload_size_mb * 1024 * 1024 + 1)
        if len(audio) > settings.voice_max_upload_size_mb * 1024 * 1024:
            raise PayloadTooLargeError()
        try:
            validate_wav(audio, max_duration_seconds=settings.voice_max_duration_seconds)
        except InvalidAudioError:
            raise InvalidRequestError(
                "The WAV recording is invalid or exceeds its duration limit"
            ) from None
        transcript = await gemini.transcribe_audio(audio)
        privacy = inspect_ai_question(
            transcript,
            maximum_length=min(2000, settings.ai_max_question_length),
            language=language,
        )
        if not privacy.allowed:
            raise InvalidRequestError(
                "The transcript contains information that cannot be processed"
            )
        return TranscriptionResponse(
            transcript=privacy.normalized_question or "", language=language
        )
    finally:
        await file.close()
