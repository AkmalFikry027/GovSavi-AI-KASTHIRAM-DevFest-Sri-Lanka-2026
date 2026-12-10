"""Public, privacy-screened GovAI answer endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.core.config import Settings, get_settings
from app.core.security.authorization import AuthorizationContext
from app.modules.assistant.models import AssistantRequest, AssistantResponse
from app.modules.assistant.service import AssistantExecutionContext, AssistantService
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.knowledge.enums import RetrievalMode
from app.shared.dependencies.assistant import get_assistant_service
from app.shared.dependencies.authentication import optional_authentication

router = APIRouter(prefix="/assistant", tags=["GovAI assistant"])


@router.post("/answers", response_model=AssistantResponse)
async def answer_question(
    payload: AssistantRequest,
    response: Response,
    settings: Annotated[Settings, Depends(get_settings)],
    principal: Annotated[
        AuthenticatedPrincipal | None,
        Depends(optional_authentication),
    ],
    service: Annotated[AssistantService, Depends(get_assistant_service)],
) -> AssistantResponse:
    """Answer public service questions without loading citizen account context."""
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    mode = (
        RetrievalMode.SYNTHETIC_DEMO
        if settings.ai_synthetic_demo_enabled
        else RetrievalMode.FACTUAL
    )
    return await service.answer(
        payload,
        context=AssistantExecutionContext(
            authorization=(
                AuthorizationContext.authenticated(principal)
                if principal is not None
                else AuthorizationContext.guest()
            ),
            retrieval_mode=mode,
            demonstration_authorized=settings.ai_synthetic_demo_enabled,
        ),
    )
