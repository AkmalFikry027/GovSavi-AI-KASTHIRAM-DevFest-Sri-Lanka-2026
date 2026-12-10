"""Completeness summaries and version-bound citizen review confirmations."""

from typing import Literal

from app.core.exceptions import InvalidRequestError, ResourceConflictError
from app.modules.applications.models import ApplicationDraft, ReviewConfirmation
from app.modules.applications.repository import ApplicationDraftRepository
from app.modules.applications.service import ApplicationDraftService
from app.modules.documents.models import DocumentChecklistResponse
from app.modules.documents.service import DocumentAssistanceService
from app.modules.forms.models import FormFieldError
from app.modules.forms.service import FormService
from app.shared.schemas.domain import CitizenID, DomainModel, PositiveVersion


class ApplicationReviewSummary(DomainModel):
    draft_id: str
    draft_version: PositiveVersion
    catalogue_record_version: PositiveVersion
    is_complete: bool
    missing_field_ids: tuple[str, ...]
    invalid_fields: tuple[FormFieldError, ...]
    missing_document_ids: tuple[str, ...]
    confirmation_valid: bool
    can_confirm: bool
    disclaimer: str


class ReviewConfirmationRequest(DomainModel):
    expected_version: PositiveVersion
    citizen_confirmed: Literal[True]


class ReviewConfirmationResponse(DomainModel):
    draft_id: str
    draft_version: PositiveVersion
    confirmation: ReviewConfirmation
    disclaimer: str


_REVIEW_DISCLAIMERS = {
    "en": "Demonstration review only. This does not submit an official government application.",
    "si": "නිරූපණ සමාලෝචනයක් පමණි. මෙයින් නිල රාජ්‍ය අයදුම්පතක් ඉදිරිපත් නොවේ.",
    "ta": "விளக்க மதிப்பாய்வு மட்டுமே. இது அதிகாரப்பூர்வ அரசாங்க விண்ணப்பத்தைச் சமர்ப்பிக்காது.",
}


class ApplicationReviewService:
    def __init__(
        self,
        drafts: ApplicationDraftService,
        repository: ApplicationDraftRepository,
        forms: FormService,
        documents: DocumentAssistanceService,
    ) -> None:
        self._drafts = drafts
        self._repository = repository
        self._forms = forms
        self._documents = documents

    async def get_summary(
        self, owner_id: CitizenID, draft_id: str
    ) -> tuple[ApplicationDraft, ApplicationReviewSummary]:
        draft = self._drafts.get(owner_id, draft_id)
        validation = self._forms.validate(
            draft.template_id, draft.template_version, draft.language, draft.answers
        )
        checklist: DocumentChecklistResponse = await self._documents.get_checklist(
            owner_id, draft_id
        )
        missing_fields = tuple(
            error.field_id for error in validation.errors if error.code == "required"
        )
        invalid_fields = tuple(error for error in validation.errors if error.code != "required")
        complete = validation.valid and not checklist.missing_required_document_ids
        confirmation = draft.review_confirmation
        confirmed = (
            confirmation is not None
            and confirmation.confirmed_version == draft.version
            and confirmation.confirmed_catalogue_version == checklist.catalogue_record_version
        )
        summary = ApplicationReviewSummary(
            draft_id=draft.draft_id,
            draft_version=draft.version,
            catalogue_record_version=checklist.catalogue_record_version,
            is_complete=complete,
            missing_field_ids=missing_fields,
            invalid_fields=invalid_fields,
            missing_document_ids=checklist.missing_required_document_ids,
            confirmation_valid=confirmed,
            can_confirm=complete and not confirmed,
            disclaimer=_REVIEW_DISCLAIMERS[draft.language.value],
        )
        return draft, summary

    async def confirm(
        self,
        owner_id: CitizenID,
        draft_id: str,
        request: ReviewConfirmationRequest,
    ) -> ReviewConfirmationResponse:
        draft, summary = await self.get_summary(owner_id, draft_id)
        if request.expected_version != draft.version:
            raise ResourceConflictError()
        if not summary.is_complete:
            raise InvalidRequestError()
        confirmed = self._repository.confirm_review(
            owner_id,
            draft_id,
            expected_version=request.expected_version,
            catalogue_version=summary.catalogue_record_version,
        )
        if confirmed.review_confirmation is None:
            raise InvalidRequestError()
        return ReviewConfirmationResponse(
            draft_id=confirmed.draft_id,
            draft_version=confirmed.version,
            confirmation=confirmed.review_confirmation,
            disclaimer=summary.disclaimer,
        )
