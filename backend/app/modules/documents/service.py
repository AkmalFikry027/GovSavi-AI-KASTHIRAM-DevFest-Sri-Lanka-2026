"""Catalogue-backed checklists and synthetic-only document examples."""

import re
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

from app.core.exceptions import InvalidRequestError, ResourceNotFoundError, ServiceUnavailableError
from app.modules.applications.models import ApplicationDraft, DraftDocumentProgress
from app.modules.applications.repository import ApplicationDraftRepository
from app.modules.applications.service import ApplicationDraftService
from app.modules.catalog.schemas import ServiceDetailResponse
from app.modules.catalog.service import CatalogService
from app.modules.documents.models import (
    ApplicationDocumentItem,
    DocumentChecklistResponse,
    DocumentChecklistStatus,
    DocumentQualityGuidance,
    DocumentReferenceKind,
    SyntheticCorrectionRequest,
    SyntheticDocumentReference,
    SyntheticExtractionResult,
    SyntheticSampleResponse,
)
from app.modules.forms.service import FormService
from app.shared.schemas.domain import CitizenID, SupportedLanguage

_DISCLAIMER = {
    SupportedLanguage.ENGLISH: (
        "Synthetic document assistance only. Do not upload real documents; "
        "no document was processed."
    ),
    SupportedLanguage.SINHALA: "කෘත්‍රිම ලේඛන සහාය පමණි. සැබෑ ලේඛන උඩුගත නොකරන්න; කිසිදු ලේඛනයක් සැකසුවේ නැත.",
    SupportedLanguage.TAMIL: (
        "செயற்கை ஆவண உதவி மட்டுமே. உண்மையான ஆவணங்களைப் பதிவேற்ற வேண்டாம்; எந்த ஆவணமும் செயலாக்கப்படவில்லை."
    ),
}
SYNTHETIC_REFERENCE_VALIDITY = timedelta(days=30)
_QUALITY_GUIDANCE = {
    SupportedLanguage.ENGLISH: (
        "Use a current official checklist.",
        "For a real submission, follow the department's current document instructions.",
        "This prototype accepts no file or image upload.",
    ),
    SupportedLanguage.SINHALA: (
        "වර්තමාන නිල ලේඛන ලැයිස්තුව භාවිතා කරන්න.",
        "සැබෑ ඉදිරිපත් කිරීමක් සඳහා දෙපාර්තමේන්තුවේ වර්තමාන ලේඛන උපදෙස් අනුගමනය කරන්න.",
        "මෙම මූලාකෘතිය ගොනු හෝ රූප උඩුගත කිරීම පිළිගන්නේ නැත.",
    ),
    SupportedLanguage.TAMIL: (
        "தற்போதைய அதிகாரப்பூர்வ ஆவணப் பட்டியலைப் பயன்படுத்தவும்.",
        "உண்மையான சமர்ப்பிப்புக்கு துறையின் தற்போதைய ஆவண வழிமுறைகளைப் பின்பற்றவும்.",
        "இந்த முன்மாதிரி கோப்பு அல்லது படப் பதிவேற்றத்தை ஏற்காது.",
    ),
}


class DocumentAssistanceService:
    def __init__(
        self,
        drafts: ApplicationDraftService,
        repository: ApplicationDraftRepository,
        forms: FormService,
        catalogue: CatalogService,
    ) -> None:
        self._drafts = drafts
        self._repository = repository
        self._forms = forms
        self._catalogue = catalogue

    async def _records(
        self, owner_id: CitizenID, draft_id: str
    ) -> tuple[ApplicationDraft, ServiceDetailResponse, dict[str, DraftDocumentProgress]]:
        draft = self._drafts.get(owner_id, draft_id)
        template = self._forms.get_template(draft.template_id, draft.template_version)
        try:
            service, _fallbacks = await self._catalogue.get_service_with_fallbacks(
                template.service_id, lang=draft.language.value
            )
        except RuntimeError:
            raise ServiceUnavailableError() from None
        if service is None or not service.is_published:
            raise ResourceNotFoundError()
        progress = {item.document_id: item for item in draft.document_progress}
        return draft, service, progress

    async def get_checklist(self, owner_id: CitizenID, draft_id: str) -> DocumentChecklistResponse:
        draft, service, progress = await self._records(owner_id, draft_id)
        language = draft.language
        items_list: list[ApplicationDocumentItem] = []
        for document in service.required_documents:
            state = progress.get(document.document_id)
            items_list.append(
                ApplicationDocumentItem(
                    document_id=document.document_id,
                    name=document.name,
                    description=document.description,
                    is_mandatory=document.is_mandatory,
                    sample_available=document.sample_available,
                    notes=document.notes,
                    status=state.status if state is not None else DocumentChecklistStatus.MISSING,
                    reference=state.reference if state is not None else None,
                    sample_extraction=state.sample_extraction if state is not None else None,
                )
            )
        items = tuple(items_list)
        missing = tuple(
            item.document_id
            for item in items
            if item.is_mandatory and item.status is not DocumentChecklistStatus.CHECKED
        )
        return DocumentChecklistResponse(
            draft_id=draft.draft_id,
            draft_version=draft.version,
            items=items,
            missing_required_document_ids=missing,
            quality_guidance=DocumentQualityGuidance(
                selected_language=language,
                items=_QUALITY_GUIDANCE[language],
                disclaimer=_DISCLAIMER[language],
            ),
            disclaimer=_DISCLAIMER[language],
            catalogue_record_version=service.record_version,
            source_name=service.source_metadata.source_name,
            source_url=service.source_metadata.source_url,
            verification_status=service.source_metadata.verification_status,
            last_reviewed_date=service.source_metadata.last_reviewed_date,
            review_due_date=service.source_metadata.review_due_date,
            source_references=tuple(service.source_metadata.source_references),
        )

    async def _update_progress(
        self,
        owner_id: CitizenID,
        draft: ApplicationDraft,
        progress: dict[str, DraftDocumentProgress],
        updated: DraftDocumentProgress,
        expected_version: int,
    ) -> ApplicationDraft:
        progress[updated.document_id] = updated
        return self._repository.update_document_progress(
            owner_id,
            draft.draft_id,
            expected_version=expected_version,
            document_progress=tuple(progress[key] for key in sorted(progress)),
        )

    async def update_status(
        self,
        owner_id: CitizenID,
        draft_id: str,
        document_id: str,
        *,
        expected_version: int,
        status: DocumentChecklistStatus,
    ) -> ApplicationDraft:
        draft, service, progress = await self._records(owner_id, draft_id)
        document = next(
            (item for item in service.required_documents if item.document_id == document_id), None
        )
        if document is None:
            raise ResourceNotFoundError()
        current = progress.get(document_id, DraftDocumentProgress(document_id=document_id))
        updated = current.model_copy(update={"status": status})
        return await self._update_progress(owner_id, draft, progress, updated, expected_version)

    async def add_synthetic_sample(
        self,
        owner_id: CitizenID,
        draft_id: str,
        document_id: str,
        *,
        expected_version: int,
    ) -> SyntheticSampleResponse:
        draft, service, progress = await self._records(owner_id, draft_id)
        document = next(
            (item for item in service.required_documents if item.document_id == document_id), None
        )
        if document is None:
            raise ResourceNotFoundError()
        now = datetime.now(UTC)
        reference = SyntheticDocumentReference(
            reference_id=f"demo-{uuid4().hex}",
            document_id=document_id,
            kind=DocumentReferenceKind.SYNTHETIC_SAMPLE,
            created_at=now,
            expires_at=now + SYNTHETIC_REFERENCE_VALIDITY,
        )
        extraction = SyntheticExtractionResult(
            reference_id=reference.reference_id,
            fields={"sample_code": "DEMO-0000", "sample_date": "2000-01-01"},
        )
        current = progress.get(document_id, DraftDocumentProgress(document_id=document_id))
        updated = current.model_copy(
            update={"reference": reference, "sample_extraction": extraction}
        )
        saved = await self._update_progress(owner_id, draft, progress, updated, expected_version)
        return SyntheticSampleResponse(
            draft_id=saved.draft_id,
            draft_version=saved.version,
            document=ApplicationDocumentItem(
                document_id=document.document_id,
                name=document.name,
                description=document.description,
                is_mandatory=document.is_mandatory,
                sample_available=document.sample_available,
                notes=None,
                status=updated.status,
                reference=reference,
                sample_extraction=extraction,
            ),
            disclaimer=_DISCLAIMER[draft.language],
        )

    async def correct_synthetic_sample(
        self,
        owner_id: CitizenID,
        draft_id: str,
        document_id: str,
        payload: SyntheticCorrectionRequest,
    ) -> ApplicationDraft:
        draft, service, progress = await self._records(owner_id, draft_id)
        if not any(item.document_id == document_id for item in service.required_documents):
            raise ResourceNotFoundError()
        current = progress.get(document_id)
        if (
            current is None
            or current.reference is None
            or current.reference.kind is not DocumentReferenceKind.SYNTHETIC_SAMPLE
            or current.reference.reference_id != payload.reference_id
            or current.sample_extraction is None
        ):
            raise ResourceNotFoundError()
        for key, value in payload.corrections.items():
            if key == "sample_code":
                if re.fullmatch(r"DEMO-[0-9]{4}", value) is None:
                    raise InvalidRequestError()
            elif key == "sample_date":
                try:
                    date.fromisoformat(value)
                except ValueError:
                    raise InvalidRequestError() from None
            else:
                raise InvalidRequestError()
        fields = current.sample_extraction.fields | payload.corrections
        extraction = current.sample_extraction.model_copy(
            update={
                "fields": fields,
                "corrected_fields": tuple(
                    sorted(
                        set(current.sample_extraction.corrected_fields) | set(payload.corrections)
                    )
                ),
            }
        )
        updated = current.model_copy(update={"sample_extraction": extraction})
        return await self._update_progress(
            owner_id, draft, progress, updated, payload.expected_version
        )
