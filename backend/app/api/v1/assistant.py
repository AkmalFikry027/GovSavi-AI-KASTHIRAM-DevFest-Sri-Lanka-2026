"""Public, privacy-screened GovAI answer endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.core.security.authorization import AuthorizationContext
from app.db import FirestoreClientProvider, get_firestore_provider
from app.modules.assistant.models import AssistantRequest, AssistantResponse
from app.modules.assistant.service import AssistantExecutionContext, AssistantService
from app.modules.auth.models import AuthenticatedPrincipal
from app.shared.dependencies.assistant import get_assistant_service
from app.shared.dependencies.authentication import optional_authentication

router = APIRouter(prefix="/assistant", tags=["GovAI assistant"])


@router.post("/answers", response_model=AssistantResponse)
async def answer_question(
    payload: AssistantRequest,
    request: Request,
    response: Response,
    service: Annotated[AssistantService, Depends(get_assistant_service)],
    principal: Annotated[
        AuthenticatedPrincipal | None,
        Depends(optional_authentication),
    ],
    firestore: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
) -> AssistantResponse:
    """Answer a public guidance question without loading citizen account context."""
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    subject = (
        f"uid:{principal.firebase_uid}"
        if principal is not None
        else f"guest:{request.client.host if request.client else 'unknown'}"
    )
    await request.app.state.assistant_usage_quota.consume(firestore, subject)
    return await service.answer(
        payload,
        context=AssistantExecutionContext(
            authorization=(
                AuthorizationContext.authenticated(principal)
                if principal is not None
                else AuthorizationContext.guest()
            ),
        ),
    )
