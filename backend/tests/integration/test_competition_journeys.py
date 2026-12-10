"""Synthetic end-to-end service-layer workflows for the three showcase journeys."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.modules.applications.repository import InMemoryApplicationDraftRepository
from app.modules.applications.review import ApplicationReviewService, ReviewConfirmationRequest
from app.modules.applications.service import ApplicationDraftService
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.catalog.service import CatalogService
from app.modules.documents.models import DocumentChecklistStatus
from app.modules.documents.service import DocumentAssistanceService
from app.modules.forms.service import FormService
from app.modules.journeys.repository import InMemorySavedJourneyRepository
from app.modules.journeys.saved_models import SavedJourney
from app.modules.journeys.service import JourneyPreviewService
from app.modules.submission.models import SimulatedSubmissionRequest
from app.modules.submission.service import SimulatedSubmissionService
from app.shared.schemas.domain import SupportedLanguage


@pytest.mark.parametrize(
    ("service_id", "template_id", "answers"),
    [
        (
            "srv_birth_certificate_copy",
            "birth_certificate_demo",
            {"record_year": 2000, "delivery_method": "collection"},
        ),
        (
            "srv_passport_ordinary",
            "passport_demo",
            {"application_type": "first", "urgent_service": False},
        ),
        (
            "srv_senior_pension",
            "pension_demo",
            {"expected_retirement_year": 2030, "has_current_checklist": True},
        ),
    ],
)
@pytest.mark.anyio
async def test_showcase_journey_discovery_to_simulated_receipt(service_id, template_id, answers):
    owner = uuid4()
    catalogue = CatalogService(InMemoryCatalogRepository())
    forms = FormService()
    repository = InMemoryApplicationDraftRepository()
    drafts = ApplicationDraftService(repository, forms)
    documents = DocumentAssistanceService(drafts, repository, forms, catalogue)
    reviews = ApplicationReviewService(drafts, repository, forms, documents)
    submissions = SimulatedSubmissionService(repository, reviews, forms)

    service, _ = await catalogue.get_service_with_fallbacks(service_id, lang="en")
    assert service is not None and service.is_published
    preview = await JourneyPreviewService(catalogue).create_preview(
        service_id, SupportedLanguage.ENGLISH
    )
    now = datetime.now(UTC)
    journey = SavedJourney(
        journey_id=str(uuid4()),
        owner_id=owner,
        preview=preview,
        created_at=now,
        updated_at=now,
    )
    saved_journey = InMemorySavedJourneyRepository().create(journey)

    draft = drafts.create(owner, template_id, 1, "en", {})
    draft = drafts.update(
        owner, draft.draft_id, expected_version=draft.version, answers=answers, status=None
    )
    checklist = await documents.get_checklist(owner, draft.draft_id)
    for item in checklist.items:
        draft = await documents.update_status(
            owner,
            draft.draft_id,
            item.document_id,
            expected_version=draft.version,
            status=DocumentChecklistStatus.CHECKED,
        )
    summary_draft, summary = await reviews.get_summary(owner, draft.draft_id)
    assert summary.is_complete
    confirmed = await reviews.confirm(
        owner,
        draft.draft_id,
        ReviewConfirmationRequest(expected_version=summary_draft.version, citizen_confirmed=True),
    )
    submission = await submissions.submit(
        owner,
        draft.draft_id,
        SimulatedSubmissionRequest(
            expected_version=confirmed.draft_version,
            idempotency_key=f"journey-{uuid4().hex}-key",
        ),
    )

    assert saved_journey.preview.service.service_id == service_id
    assert submission.receipt.service_id == service_id
    assert submission.receipt.is_simulated is True
    assert submission.receipt.real_submission_succeeded is False
    tracked = submissions.get(owner, draft.draft_id)
    assert tracked.receipt.receipt_id == submission.receipt.receipt_id
