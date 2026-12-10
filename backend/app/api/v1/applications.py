"""Authenticated citizen-owned application draft API."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.core.security.authorization import AuthorizationContext, AuthorizationPolicy, Permission
from app.modules.applications.models import ApplicationDraft, DraftID
from app.modules.applications.review import (
    ApplicationReviewService,
    ApplicationReviewSummary,
    ReviewConfirmationRequest,
    ReviewConfirmationResponse,
)
from app.modules.applications.schemas import (
    DraftCreateRequest,
    DraftDeleteRequest,
    DraftSyncResponse,
    DraftUpdateRequest,
)
from app.modules.applications.service import ApplicationDraftService
from app.modules.documents.models import (
    DocumentChecklistResponse,
    DocumentStatusUpdate,
    SyntheticCorrectionRequest,
    SyntheticSampleRequest,
    SyntheticSampleResponse,
)
from app.modules.documents.service import DocumentAssistanceService
from app.modules.notifications.models import NotificationKind
from app.modules.notifications.service import NotificationService
from app.modules.submission.models import (
    SimulatedSubmissionRequest,
    SubmissionCancellationRequest,
)
from app.modules.submission.service import (
    ApplicationTrackingResponse,
    SimulatedSubmissionResponse,
    SimulatedSubmissionService,
)
from app.shared.dependencies.applications import (
    get_application_draft_service,
    get_application_review_service,
    get_document_assistance_service,
    get_simulated_submission_service,
)
from app.shared.dependencies.authorization import (
    get_authorization_context,
    get_authorization_policy,
    require_active_citizen,
)
from app.shared.dependencies.notifications import get_notification_service
from app.shared.dependencies.rate_limiting import rate_limit
from app.shared.schemas.domain import CitizenID, SupportedLanguage

router = APIRouter(
    prefix="/applications",
    tags=["Applications"],
    dependencies=[Depends(rate_limit("applications", "write"))],
)


def _authorize_write(context: AuthorizationContext, policy: AuthorizationPolicy) -> CitizenID:
    active = require_active_citizen(context)
    if active.citizen_id is None:
        from app.core.exceptions import AuthenticationRequiredError

        raise AuthenticationRequiredError()
    policy.require(
        active,
        Permission.APPLICATION_PERSIST_SELF,
        resource_owner_id=active.citizen_id,
    )
    return active.citizen_id


def _owner(context: AuthorizationContext) -> CitizenID:
    active = require_active_citizen(context)
    if active.citizen_id is None:
        from app.core.exceptions import AuthenticationRequiredError

        raise AuthenticationRequiredError()
    return active.citizen_id


def _authorize_review_confirmation(
    context: AuthorizationContext, policy: AuthorizationPolicy
) -> CitizenID:
    owner = _owner(context)
    policy.require(
        context,
        Permission.APPLICATION_REVIEW_CONFIRM_SELF,
        resource_owner_id=owner,
    )
    return owner


def _authorize_simulated_submission(
    context: AuthorizationContext, policy: AuthorizationPolicy
) -> CitizenID:
    owner = _owner(context)
    policy.require(
        context,
        Permission.APPLICATION_SUBMIT_SIMULATED,
        resource_owner_id=owner,
    )
    return owner


def _publish_lifecycle_notification(
    service: NotificationService,
    owner_id: CitizenID,
    event_key: str,
    kind: NotificationKind,
    language: SupportedLanguage,
) -> None:
    service.publish_once(owner_id, event_key, kind, language)


@router.post("/drafts", response_model=ApplicationDraft, status_code=status.HTTP_201_CREATED)
def create_draft(
    payload: DraftCreateRequest,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    service: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
    notifications: Annotated[NotificationService, Depends(get_notification_service)],
) -> ApplicationDraft:
    response.headers["Cache-Control"] = "no-store"
    owner = _authorize_write(context, policy)
    draft = service.create(
        owner,
        payload.template_id,
        payload.template_version,
        payload.language,
        payload.answers,
    )
    _publish_lifecycle_notification(
        notifications,
        owner,
        f"draft:{draft.draft_id}:created:{draft.version}",
        NotificationKind.DRAFT_CREATED,
        draft.language,
    )
    return draft


@router.get("/drafts", response_model=tuple[ApplicationDraft, ...])
def list_drafts(
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    service: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
) -> tuple[ApplicationDraft, ...]:
    response.headers["Cache-Control"] = "no-store"
    owner = require_active_citizen(context).citizen_id
    if owner is None:
        from app.core.exceptions import AuthenticationRequiredError

        raise AuthenticationRequiredError()
    return service.list(owner)


@router.get("/drafts/{draft_id}", response_model=ApplicationDraft)
def get_draft(
    draft_id: DraftID,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    service: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
) -> ApplicationDraft:
    response.headers["Cache-Control"] = "no-store"
    owner = require_active_citizen(context).citizen_id
    if owner is None:
        from app.core.exceptions import AuthenticationRequiredError

        raise AuthenticationRequiredError()
    return service.get(owner, draft_id)


@router.patch("/drafts/{draft_id}", response_model=ApplicationDraft)
def update_draft(
    draft_id: DraftID,
    payload: DraftUpdateRequest,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    service: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
    notifications: Annotated[NotificationService, Depends(get_notification_service)],
) -> ApplicationDraft:
    response.headers["Cache-Control"] = "no-store"
    owner = _authorize_write(context, policy)
    draft = service.update(
        owner,
        draft_id,
        expected_version=payload.expected_version,
        answers=payload.answers,
        status=payload.status,
    )
    _publish_lifecycle_notification(
        notifications,
        owner,
        f"draft:{draft_id}:updated:{draft.version}",
        NotificationKind.DRAFT_UPDATED,
        draft.language,
    )
    return draft


@router.post("/drafts/{draft_id}/sync", response_model=DraftSyncResponse)
def sync_draft(
    draft_id: DraftID,
    payload: DraftUpdateRequest,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    service: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
) -> DraftSyncResponse:
    """Apply one version-checked draft sync; callers must resolve 409 conflicts.

    Irreversible operations such as simulated submission are deliberately not
    exposed through this retryable synchronization route.
    """
    response.headers["Cache-Control"] = "no-store"
    owner = _authorize_write(context, policy)
    draft = service.update(
        owner,
        draft_id,
        expected_version=payload.expected_version,
        answers=payload.answers,
        status=payload.status,
    )
    return DraftSyncResponse(
        draft_id=draft.draft_id,
        version=draft.version,
        updated_at=draft.updated_at,
    )


@router.delete("/drafts/{draft_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_draft(
    draft_id: DraftID,
    payload: DraftDeleteRequest,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    service: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
    notifications: Annotated[NotificationService, Depends(get_notification_service)],
) -> None:
    response.headers["Cache-Control"] = "no-store"
    owner = _authorize_write(context, policy)
    draft = service.get(owner, draft_id)
    service.delete(
        owner,
        draft_id,
        expected_version=payload.expected_version,
    )
    _publish_lifecycle_notification(
        notifications,
        owner,
        f"draft:{draft_id}:deleted:{payload.expected_version}",
        NotificationKind.DRAFT_DELETED,
        draft.language,
    )


@router.get("/drafts/{draft_id}/documents", response_model=DocumentChecklistResponse)
async def get_document_checklist(
    draft_id: DraftID,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    service: Annotated[DocumentAssistanceService, Depends(get_document_assistance_service)],
) -> DocumentChecklistResponse:
    response.headers["Cache-Control"] = "no-store"
    return await service.get_checklist(_owner(context), draft_id)


@router.post(
    "/drafts/{draft_id}/documents/{document_id}/synthetic-sample",
    response_model=SyntheticSampleResponse,
)
async def add_synthetic_document_sample(
    draft_id: DraftID,
    document_id: str,
    payload: SyntheticSampleRequest,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    service: Annotated[DocumentAssistanceService, Depends(get_document_assistance_service)],
    drafts: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
    notifications: Annotated[NotificationService, Depends(get_notification_service)],
) -> SyntheticSampleResponse:
    owner = _authorize_write(context, policy)
    response.headers["Cache-Control"] = "no-store"
    sample = await service.add_synthetic_sample(
        owner,
        draft_id,
        document_id,
        expected_version=payload.expected_version,
    )
    _publish_lifecycle_notification(
        notifications,
        owner,
        f"draft:{draft_id}:documents:{sample.draft_version}",
        NotificationKind.DOCUMENTS_UPDATED,
        drafts.get(owner, draft_id).language,
    )
    return sample


@router.patch("/drafts/{draft_id}/documents/{document_id}", response_model=ApplicationDraft)
async def update_document_status(
    draft_id: DraftID,
    document_id: str,
    payload: DocumentStatusUpdate,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    service: Annotated[DocumentAssistanceService, Depends(get_document_assistance_service)],
    notifications: Annotated[NotificationService, Depends(get_notification_service)],
) -> ApplicationDraft:
    owner = _authorize_write(context, policy)
    response.headers["Cache-Control"] = "no-store"
    draft = await service.update_status(
        owner,
        draft_id,
        document_id,
        expected_version=payload.expected_version,
        status=payload.status,
    )
    _publish_lifecycle_notification(
        notifications,
        owner,
        f"draft:{draft_id}:documents:{draft.version}",
        NotificationKind.DOCUMENTS_UPDATED,
        draft.language,
    )
    return draft


@router.patch(
    "/drafts/{draft_id}/documents/{document_id}/corrections",
    response_model=ApplicationDraft,
)
async def correct_synthetic_document_sample(
    draft_id: DraftID,
    document_id: str,
    payload: SyntheticCorrectionRequest,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    service: Annotated[DocumentAssistanceService, Depends(get_document_assistance_service)],
    notifications: Annotated[NotificationService, Depends(get_notification_service)],
) -> ApplicationDraft:
    response.headers["Cache-Control"] = "no-store"
    owner = _authorize_write(context, policy)
    draft = await service.correct_synthetic_sample(owner, draft_id, document_id, payload)
    _publish_lifecycle_notification(
        notifications,
        owner,
        f"draft:{draft_id}:documents:{draft.version}",
        NotificationKind.DOCUMENTS_UPDATED,
        draft.language,
    )
    return draft


@router.get("/drafts/{draft_id}/review", response_model=ApplicationReviewSummary)
async def get_application_review(
    draft_id: DraftID,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    service: Annotated[ApplicationReviewService, Depends(get_application_review_service)],
) -> ApplicationReviewSummary:
    response.headers["Cache-Control"] = "no-store"
    _draft, summary = await service.get_summary(_owner(context), draft_id)
    return summary


@router.post(
    "/drafts/{draft_id}/review/confirm",
    response_model=ReviewConfirmationResponse,
    dependencies=[Depends(rate_limit("application_review", "sensitive"))],
)
async def confirm_application_review(
    draft_id: DraftID,
    payload: ReviewConfirmationRequest,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    service: Annotated[ApplicationReviewService, Depends(get_application_review_service)],
    drafts: Annotated[ApplicationDraftService, Depends(get_application_draft_service)],
    notifications: Annotated[NotificationService, Depends(get_notification_service)],
) -> ReviewConfirmationResponse:
    response.headers["Cache-Control"] = "no-store"
    owner = _authorize_review_confirmation(context, policy)
    confirmation = await service.confirm(owner, draft_id, payload)
    draft = drafts.get(owner, draft_id)
    _publish_lifecycle_notification(
        notifications,
        owner,
        f"draft:{draft_id}:review:{confirmation.draft_version}",
        NotificationKind.REVIEW_CONFIRMED,
        draft.language,
    )
    return confirmation


@router.post(
    "/drafts/{draft_id}/simulated-submission",
    response_model=SimulatedSubmissionResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("application_submission", "sensitive"))],
)
async def submit_application_simulated(
    draft_id: DraftID,
    payload: SimulatedSubmissionRequest,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    service: Annotated[SimulatedSubmissionService, Depends(get_simulated_submission_service)],
    notifications: Annotated[NotificationService, Depends(get_notification_service)],
) -> SimulatedSubmissionResponse:
    response.headers["Cache-Control"] = "no-store"
    owner = _authorize_simulated_submission(context, policy)
    submitted = await service.submit(owner, draft_id, payload)
    _publish_lifecycle_notification(
        notifications,
        owner,
        f"draft:{draft_id}:submission:{submitted.receipt.receipt_id}",
        NotificationKind.SUBMISSION_RECEIVED,
        submitted.receipt.language,
    )
    return submitted


@router.get("/submissions", response_model=tuple[ApplicationTrackingResponse, ...])
def list_simulated_submissions(
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    service: Annotated[SimulatedSubmissionService, Depends(get_simulated_submission_service)],
) -> tuple[ApplicationTrackingResponse, ...]:
    response.headers["Cache-Control"] = "no-store"
    return service.list(_owner(context))


@router.get("/submissions/{draft_id}", response_model=ApplicationTrackingResponse)
def get_simulated_submission(
    draft_id: DraftID,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    service: Annotated[SimulatedSubmissionService, Depends(get_simulated_submission_service)],
) -> ApplicationTrackingResponse:
    response.headers["Cache-Control"] = "no-store"
    return service.get(_owner(context), draft_id)


@router.post("/submissions/{draft_id}/cancel", response_model=ApplicationTrackingResponse)
def cancel_simulated_submission(
    draft_id: DraftID,
    payload: SubmissionCancellationRequest,
    response: Response,
    context: Annotated[AuthorizationContext, Depends(get_authorization_context)],
    policy: Annotated[AuthorizationPolicy, Depends(get_authorization_policy)],
    service: Annotated[SimulatedSubmissionService, Depends(get_simulated_submission_service)],
    notifications: Annotated[NotificationService, Depends(get_notification_service)],
) -> ApplicationTrackingResponse:
    response.headers["Cache-Control"] = "no-store"
    owner = _authorize_write(context, policy)
    cancelled = service.cancel(owner, draft_id, payload)
    _publish_lifecycle_notification(
        notifications,
        owner,
        f"draft:{draft_id}:cancelled:{cancelled.receipt.updated_at.isoformat()}",
        NotificationKind.SUBMISSION_CANCELLED,
        cancelled.receipt.language,
    )
    return cancelled
