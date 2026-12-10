"""Citizen owned, explicitly simulated application submission and tracking."""

from __future__ import annotations

from hashlib import sha256
from typing import Literal

from app.core.exceptions import InvalidRequestError, ResourceConflictError, ResourceNotFoundError
from app.modules.applications.repository import ApplicationDraftRepository
from app.modules.applications.review import ApplicationReviewService
from app.modules.forms.service import FormService
from app.modules.submission.models import (
    SimulatedReceipt,
    SimulatedSubmissionRequest,
    SimulatedSubmissionStatus,
    SubmissionActivity,
    SubmissionCancellationRequest,
)
from app.shared.schemas.domain import (
    CitizenID,
    DomainModel,
    PositiveVersion,
    SupportedLanguage,
    UTCTimestamp,
)

_DISCLAIMER = {
    "en": "Demonstration only. This receipt is not an official government submission or decision.",
    "si": "නිරූපණයක් පමණි. මෙය නිල රාජ්‍ය ඉදිරිපත් කිරීමක් හෝ තීරණයක් නොවේ.",
    "ta": "விளக்கத்திற்காக மட்டுமே. இது அதிகாரப்பூர்வ அரசாங்க சமர்ப்பிப்பு அல்லது முடிவு அல்ல.",
}


class SimulatedSubmissionResponse(DomainModel):
    receipt: SimulatedReceiptResponse
    disclaimer: str


class ApplicationTrackingResponse(DomainModel):
    receipt: SimulatedReceiptResponse
    disclaimer: str


class SimulatedReceiptResponse(DomainModel):
    """Public receipt projection without account identifiers or deduplication material."""

    receipt_id: str
    draft_id: str
    service_id: str
    template_id: str
    template_version: PositiveVersion
    language: SupportedLanguage
    submitted_draft_version: PositiveVersion
    status: SimulatedSubmissionStatus
    is_simulated: Literal[True]
    label: Literal["DEMONSTRATION RECEIPT — NOT AN OFFICIAL SUBMISSION"]
    real_submission_succeeded: Literal[False]
    activity: tuple[SubmissionActivity, ...]
    created_at: UTCTimestamp
    updated_at: UTCTimestamp

    @classmethod
    def from_domain(cls, receipt: SimulatedReceipt) -> SimulatedReceiptResponse:
        data = receipt.model_dump(exclude={"owner_id", "idempotency_key_hash"})
        return cls.model_validate(data)


class SimulatedSubmissionService:
    def __init__(
        self,
        repository: ApplicationDraftRepository,
        reviews: ApplicationReviewService,
        forms: FormService,
    ) -> None:
        self._repository = repository
        self._reviews = reviews
        self._forms = forms

    async def submit(
        self,
        owner_id: CitizenID,
        draft_id: str,
        request: SimulatedSubmissionRequest,
    ) -> SimulatedSubmissionResponse:
        key_hash = sha256(request.idempotency_key.encode("ascii")).hexdigest()
        existing = self._repository.get_submission(owner_id, draft_id)
        if existing is not None:
            if existing.idempotency_key_hash != key_hash:
                raise ResourceConflictError()
            return SimulatedSubmissionResponse(
                receipt=SimulatedReceiptResponse.from_domain(existing),
                disclaimer=_DISCLAIMER[existing.language.value],
            )

        draft, review = await self._reviews.get_summary(owner_id, draft_id)
        if request.expected_version != draft.version:
            raise ResourceConflictError()
        if not review.is_complete or not review.confirmation_valid:
            raise InvalidRequestError()
        template = self._forms.get_template(draft.template_id, draft.template_version)
        receipt = self._repository.submit_simulated(
            owner_id,
            draft_id,
            expected_version=request.expected_version,
            idempotency_key_hash=key_hash,
            service_id=template.service_id,
        )
        return SimulatedSubmissionResponse(
            receipt=SimulatedReceiptResponse.from_domain(receipt),
            disclaimer=_DISCLAIMER[draft.language.value],
        )

    def list(self, owner_id: CitizenID) -> tuple[ApplicationTrackingResponse, ...]:
        return tuple(
            ApplicationTrackingResponse(
                receipt=SimulatedReceiptResponse.from_domain(receipt),
                disclaimer=_DISCLAIMER[receipt.language.value],
            )
            for receipt in self._repository.list_submissions(owner_id)
        )

    def get(self, owner_id: CitizenID, draft_id: str) -> ApplicationTrackingResponse:
        receipt = self._repository.get_submission(owner_id, draft_id)
        if receipt is None:
            raise ResourceNotFoundError()
        return ApplicationTrackingResponse(
            receipt=SimulatedReceiptResponse.from_domain(receipt),
            disclaimer=_DISCLAIMER[receipt.language.value],
        )

    def cancel(
        self,
        owner_id: CitizenID,
        draft_id: str,
        request: SubmissionCancellationRequest,
    ) -> ApplicationTrackingResponse:
        receipt = self._repository.update_submission_status(
            owner_id,
            draft_id,
            expected_version=request.expected_version,
            status=SimulatedSubmissionStatus.CANCELLED,
        )
        return ApplicationTrackingResponse(
            receipt=SimulatedReceiptResponse.from_domain(receipt),
            disclaimer=_DISCLAIMER[receipt.language.value],
        )
