"""Build non-persistent journey previews from published catalogue records."""

from typing import Literal

from app.core.exceptions import ResourceNotFoundError, ServiceUnavailableError
from app.modules.catalog.models import VerificationStatus
from app.modules.catalog.repository import CatalogRepository
from app.modules.catalog.schemas import ServiceDetailResponse
from app.modules.catalog.service import CatalogService
from app.modules.journeys.models import (
    JourneyPreview,
    JourneyProvenance,
    JourneyRequiredDocument,
    JourneyServiceReference,
    JourneyStepPreview,
)
from app.shared.schemas.domain import SupportedLanguage

_PREVIEW_DISCLAIMERS = {
    SupportedLanguage.ENGLISH: (
        "Preview only. This does not create or submit a government application."
    ),
    SupportedLanguage.SINHALA: ("පෙරදසුනක් පමණි. මෙයින් රාජ්‍ය අයදුම්පතක් නිර්මාණය කිරීමක් හෝ ඉදිරිපත් කිරීමක් සිදු නොවේ."),
    SupportedLanguage.TAMIL: ("முன்னோட்டம் மட்டுமே. இது அரசாங்க விண்ணப்பத்தை உருவாக்கவோ சமர்ப்பிக்கவோ செய்யாது."),
}
_DEMO_DISCLAIMERS = {
    SupportedLanguage.ENGLISH: (
        "DEMO ONLY: This uses synthetic catalogue data. Preview only; no government "
        "application is created or submitted."
    ),
    SupportedLanguage.SINHALA: (
        "නිරූපණය සඳහා පමණි: කෘත්‍රිම සේවා නාමාවලි දත්ත භාවිතා කරයි. පෙරදසුනක් පමණි; "
        "රාජ්‍ය අයදුම්පතක් නිර්මාණය කිරීමක් හෝ ඉදිරිපත් කිරීමක් සිදු නොවේ."
    ),
    SupportedLanguage.TAMIL: (
        "செயல்விளக்கத்திற்காக மட்டுமே: செயற்கையான சேவைப் பட்டியல் தரவைப் பயன்படுத்துகிறது. "
        "முன்னோட்டம் மட்டுமே; அரசாங்க விண்ணப்பம் எதுவும் உருவாக்கப்படவோ சமர்ப்பிக்கப்படவோ இல்லை."
    ),
}


class JourneyPreviewService:
    """Project an existing published service into a localized journey preview."""

    def __init__(self, catalogue: CatalogService) -> None:
        self._catalogue = catalogue

    async def create_preview(
        self,
        service_id: str,
        language: SupportedLanguage,
    ) -> JourneyPreview:
        try:
            service = await self._catalogue.get_service(service_id, lang=language.value)
        except RuntimeError:
            raise ServiceUnavailableError() from None
        if service is None or not service.is_published:
            raise ResourceNotFoundError()

        verification_status = VerificationStatus(service.source_metadata.verification_status)
        is_demo = service.is_demo or verification_status is VerificationStatus.SYNTHETIC_DEMO
        fallback_applied = await self._projected_fallback_applied(service, language)
        missing_information: list[
            Literal["application_steps", "required_documents", "source_references"]
        ] = []
        if not service.application_steps:
            missing_information.append("application_steps")
        if not service.required_documents:
            missing_information.append("required_documents")
        if not (service.source_metadata.source_url or service.source_metadata.source_references):
            missing_information.append("source_references")

        return JourneyPreview(
            preview_id=(
                f"journey-preview:{service.service_id}:v{service.record_version}:{language.value}"
            ),
            service=JourneyServiceReference(
                service_id=service.service_id,
                department_id=service.department_id,
                department_name=service.department.name,
                title=service.title,
                description=service.description,
                record_version=service.record_version,
                verification_status=verification_status,
                is_demo=is_demo,
            ),
            steps=tuple(
                JourneyStepPreview(
                    step_number=step.step_number,
                    title=step.title,
                    description=step.description,
                )
                for step in service.application_steps
            ),
            required_documents=tuple(
                JourneyRequiredDocument(
                    document_id=document.document_id,
                    name=document.name,
                    description=document.description,
                    is_mandatory=document.is_mandatory,
                    sample_available=document.sample_available,
                    notes=document.notes,
                )
                for document in service.required_documents
            ),
            selected_language=service.selected_language,
            fallback_applied=fallback_applied,
            provenance=JourneyProvenance(
                source_name=service.source_metadata.source_name,
                source_url=service.source_metadata.source_url,
                last_reviewed_date=service.source_metadata.last_reviewed_date,
                review_due_date=service.source_metadata.review_due_date,
                verification_status=verification_status,
                source_references=tuple(service.source_metadata.source_references),
            ),
            is_demo=is_demo,
            disclaimer=(_DEMO_DISCLAIMERS[language] if is_demo else _PREVIEW_DISCLAIMERS[language]),
            missing_information=tuple(missing_information),
        )

    async def _projected_fallback_applied(
        self,
        service: ServiceDetailResponse,
        language: SupportedLanguage,
    ) -> bool:
        """Compute fallback only across localized fields projected into JourneyPreview."""
        if language is SupportedLanguage.ENGLISH or not service.fallback_applied:
            return False

        repository: object = getattr(self._catalogue, "_repository", None)
        if not isinstance(repository, CatalogRepository):
            return service.fallback_applied

        try:
            domain_service = await repository.get_service(service.service_id)
            domain_department = await repository.get_department(service.department_id)
        except RuntimeError:
            raise ServiceUnavailableError() from None

        if domain_service is None or domain_department is None:
            return service.fallback_applied

        if domain_service.title.localize(language)[1]:
            return True
        if domain_service.description.localize(language)[1]:
            return True
        if domain_department.name.localize(language)[1]:
            return True
        for step in domain_service.application_steps:
            if step.title.localize(language)[1] or step.description.localize(language)[1]:
                return True
        for document in domain_service.required_documents:
            if document.name.localize(language)[1]:
                return True
            if document.description is not None and document.description.localize(language)[1]:
                return True
            if document.notes is not None and document.notes.localize(language)[1]:
                return True
        return False
