"""Unit tests for catalogue-backed journey previews."""

import pytest

from app.core.exceptions import ResourceNotFoundError, ServiceUnavailableError
from app.modules.catalog.fixtures import get_demo_departments, get_demo_services
from app.modules.catalog.models import (
    ApplicationStep,
    DocumentRequirement,
    EligibilityCriterion,
    FeeItem,
    FeeStructure,
    MultilingualText,
)
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.catalog.service import CatalogService
from app.modules.journeys.service import JourneyPreviewService
from app.shared.schemas.domain import SupportedLanguage


@pytest.fixture
def journey_preview_service() -> JourneyPreviewService:
    return JourneyPreviewService(CatalogService(InMemoryCatalogRepository()))


@pytest.mark.asyncio
async def test_preview_uses_published_service_steps_documents_and_provenance(
    journey_preview_service: JourneyPreviewService,
):
    preview = await journey_preview_service.create_preview(
        "srv_passport_ordinary",
        SupportedLanguage.ENGLISH,
    )

    assert preview.persistent is False
    assert preview.preview_id == "journey-preview:srv_passport_ordinary:v3:en"
    assert preview.service.service_id == "srv_passport_ordinary"
    assert [step.step_number for step in preview.steps] == [1, 2, 3, 4]
    assert preview.required_documents
    assert preview.required_documents[0].document_id == "doc_nic"
    assert preview.provenance.source_references
    assert preview.provenance.verification_status.value == "verified_official"
    assert preview.is_demo is True
    assert "DEMO ONLY" in preview.disclaimer
    assert "no government application is created or submitted" in preview.disclaimer
    assert preview.missing_information == ()


@pytest.mark.asyncio
async def test_preview_localizes_sinhala_and_tamil(journey_preview_service: JourneyPreviewService):
    sinhala = await journey_preview_service.create_preview(
        "srv_passport_ordinary",
        SupportedLanguage.SINHALA,
    )
    tamil = await journey_preview_service.create_preview(
        "srv_passport_ordinary",
        SupportedLanguage.TAMIL,
    )

    assert sinhala.selected_language is SupportedLanguage.SINHALA
    assert "ශ්‍රී ලාංකික" in sinhala.service.title
    assert "නිරූපණය සඳහා පමණි" in sinhala.disclaimer
    assert "පෙරදසුනක්" in sinhala.disclaimer
    assert tamil.selected_language is SupportedLanguage.TAMIL
    assert "இலங்கை" in tamil.service.title
    assert "செயல்விளக்கத்திற்காக மட்டுமே" in tamil.disclaimer
    assert "முன்னோட்டம்" in tamil.disclaimer


@pytest.mark.asyncio
async def test_preview_reports_catalogue_language_fallback():
    passport = next(
        service for service in get_demo_services() if service.service_id == "srv_passport_ordinary"
    )
    service_without_sinhala_title = passport.model_copy(
        update={"title": passport.title.model_copy(update={"si": None})}
    )
    catalogue = CatalogService(
        InMemoryCatalogRepository(
            services=[service_without_sinhala_title],
            departments=get_demo_departments(),
        )
    )

    preview = await JourneyPreviewService(catalogue).create_preview(
        "srv_passport_ordinary",
        SupportedLanguage.SINHALA,
    )

    assert preview.fallback_applied is True
    assert preview.service.title == passport.title.en
    assert preview.selected_language is SupportedLanguage.SINHALA


@pytest.mark.asyncio
async def test_preview_identifies_catalogue_fields_that_are_not_provided(
    journey_preview_service: JourneyPreviewService,
):
    preview = await journey_preview_service.create_preview(
        "srv_birth_certificate_copy",
        SupportedLanguage.ENGLISH,
    )

    assert preview.steps
    assert preview.required_documents == ()
    assert preview.missing_information == ("required_documents",)


@pytest.mark.asyncio
@pytest.mark.parametrize("service_id", ["does_not_exist", "srv_draft_unreleased_scheme"])
async def test_preview_hides_unknown_and_unpublished_services(
    journey_preview_service: JourneyPreviewService,
    service_id: str,
):
    with pytest.raises(ResourceNotFoundError):
        await journey_preview_service.create_preview(service_id, SupportedLanguage.ENGLISH)


@pytest.mark.asyncio
async def test_preview_maps_catalogue_unavailability_to_safe_service_error():
    class UnavailableCatalog:
        async def get_service_with_fallbacks(self, service_id: str, lang: str | None = None):
            del service_id, lang
            raise RuntimeError("private database connection detail")

    service = JourneyPreviewService(UnavailableCatalog())  # type: ignore[arg-type]
    with pytest.raises(ServiceUnavailableError) as error:
        await service.create_preview("srv_passport_ordinary", SupportedLanguage.ENGLISH)

    assert "private database connection detail" not in str(error.value)


@pytest.mark.asyncio
async def test_preview_uses_single_catalogue_read_for_projection_and_fallback():
    class CountingRepository(InMemoryCatalogRepository):
        service_reads = 0
        department_reads = 0

        async def get_service(self, service_id: str):
            self.service_reads += 1
            return await super().get_service(service_id)

        async def get_department(self, department_id: str):
            self.department_reads += 1
            return await super().get_department(department_id)

    repository = CountingRepository()
    catalogue = CatalogService(repository)
    preview = await JourneyPreviewService(catalogue).create_preview(
        "srv_passport_ordinary",
        SupportedLanguage.SINHALA,
    )

    assert preview.fallback_applied is True
    assert repository.service_reads == 1
    assert repository.department_reads == 1


def _fully_localized_service_and_dept():
    passport = next(
        service for service in get_demo_services() if service.service_id == "srv_passport_ordinary"
    )
    immigration = next(
        dept for dept in get_demo_departments() if dept.department_id == passport.department_id
    )
    localized_dept = immigration.model_copy(
        update={
            "name": MultilingualText(en="Dept EN", si="දෙපාර්තමේන්තුව", ta="திணைக்களம்"),
            "description": MultilingualText(en="Dept Desc EN", si=None, ta=None),
            "office_address": MultilingualText(en="Address EN", si=None, ta=None),
        }
    )
    localized_service = passport.model_copy(
        update={
            "title": MultilingualText(en="Title EN", si="සිංහල මාතෘකාව", ta="தமிழ் தலைப்பு"),
            "description": MultilingualText(en="Desc EN", si="සිංහල විස්තරය", ta="தமிழ் விளக்கம்"),
            "processing_time": MultilingualText(en="30 days", si=None, ta=None),
            "eligibility": [
                EligibilityCriterion(
                    criterion_id="crit_1",
                    description=MultilingualText(en="Citizen only", si=None, ta=None),
                )
            ],
            "fee_structure": FeeStructure(
                is_free=False,
                fees=[
                    FeeItem(
                        fee_type=MultilingualText(en="Fee EN", si=None, ta=None),
                        amount_lkr=1000.0,
                        notes=MultilingualText(en="Fee note EN", si=None, ta=None),
                    )
                ],
            ),
            "application_steps": [
                ApplicationStep(
                    step_number=1,
                    title=MultilingualText(en="Step 1", si="පියවර 1", ta="படி 1"),
                    description=MultilingualText(
                        en="Step 1 desc", si="පියවර 1 විස්තරය", ta="படி 1 விளக்கம்"
                    ),
                )
            ],
            "required_documents": [
                DocumentRequirement(
                    document_id="doc_1",
                    name=MultilingualText(en="Doc 1", si="ලේඛනය 1", ta="ஆவணம் 1"),
                    description=MultilingualText(en="Doc desc", si="ලේඛන විස්තරය", ta="ஆவண விளக்கம்"),
                    notes=MultilingualText(en="Doc note", si="සටහන", ta="குறிப்பு"),
                )
            ],
        }
    )
    return localized_service, localized_dept


@pytest.mark.asyncio
async def test_preview_ignores_fallback_from_excluded_catalogue_fields():
    localized_service, localized_dept = _fully_localized_service_and_dept()
    catalogue = CatalogService(
        InMemoryCatalogRepository(
            services=[localized_service],
            departments=[localized_dept],
        )
    )

    sinhala = await JourneyPreviewService(catalogue).create_preview(
        "srv_passport_ordinary",
        SupportedLanguage.SINHALA,
    )
    tamil = await JourneyPreviewService(catalogue).create_preview(
        "srv_passport_ordinary",
        SupportedLanguage.TAMIL,
    )

    assert sinhala.fallback_applied is False
    assert tamil.fallback_applied is False


@pytest.mark.asyncio
async def test_preview_detects_fallback_when_multiple_or_empty_projected_fields_used():
    localized_service, localized_dept = _fully_localized_service_and_dept()

    # Multiple projected fields missing Sinhala (step description and document notes)
    multi_fallback = localized_service.model_copy(
        update={
            "application_steps": [
                ApplicationStep(
                    step_number=1,
                    title=MultilingualText(en="Step 1", si="පියවර 1"),
                    description=MultilingualText(en="Step 1 desc", si=None),
                )
            ],
            "required_documents": [
                DocumentRequirement(
                    document_id="doc_1",
                    name=MultilingualText(en="Doc 1", si="ලේඛනය 1"),
                    description=MultilingualText(en="Doc desc", si="ලේඛන විස්තරය"),
                    notes=MultilingualText(en="Doc note", si=None),
                )
            ],
        }
    )
    multi_preview = await JourneyPreviewService(
        CatalogService(
            InMemoryCatalogRepository(
                services=[multi_fallback],
                departments=[localized_dept],
            )
        )
    ).create_preview("srv_passport_ordinary", SupportedLanguage.SINHALA)
    assert multi_preview.fallback_applied is True

    # Empty steps and documents with localized core fields must not report fallback
    empty_arrays = localized_service.model_copy(
        update={"application_steps": [], "required_documents": []}
    )
    empty_preview = await JourneyPreviewService(
        CatalogService(
            InMemoryCatalogRepository(
                services=[empty_arrays],
                departments=[localized_dept],
            )
        )
    ).create_preview("srv_passport_ordinary", SupportedLanguage.TAMIL)
    assert empty_preview.steps == ()
    assert empty_preview.required_documents == ()
    assert empty_preview.fallback_applied is False
    assert empty_preview.missing_information == ("application_steps", "required_documents")

    # English request never reports fallback
    english_preview = await JourneyPreviewService(
        CatalogService(
            InMemoryCatalogRepository(
                services=[multi_fallback],
                departments=[localized_dept],
            )
        )
    ).create_preview("srv_passport_ordinary", SupportedLanguage.ENGLISH)
    assert english_preview.fallback_applied is False
