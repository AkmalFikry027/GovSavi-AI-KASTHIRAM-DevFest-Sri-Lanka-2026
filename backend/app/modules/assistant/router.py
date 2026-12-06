from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException

from app.core.config import get_settings

from .providers.gemini import GeminiProvider, ProviderUnavailable
from .schemas import AssistantRequest, AssistantResponse
from .service import respond

router = APIRouter(prefix="/api/v1/assistant", tags=["assistant"])


@lru_cache
def get_provider() -> GeminiProvider:
    return GeminiProvider(get_settings())


@router.post("/message", response_model=AssistantResponse)
async def message(request: AssistantRequest, provider: GeminiProvider = Depends(get_provider)) -> AssistantResponse:
    if request.application_id:
        raise HTTPException(status_code=501, detail="Application integration is unavailable")
    try:
        return await respond(request, provider)
    except ProviderUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
