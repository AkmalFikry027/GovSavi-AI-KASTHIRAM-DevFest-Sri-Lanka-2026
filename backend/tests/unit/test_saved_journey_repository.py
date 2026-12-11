from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.core.exceptions import ResourceConflictError, ResourceNotFoundError
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.catalog.service import CatalogService
from app.modules.journeys.models import JourneyPreview
from app.modules.journeys.repository import InMemorySavedJourneyRepository
from app.modules.journeys.saved_models import JourneyProgressPatch, SavedJourney
from app.modules.journeys.service import JourneyPreviewService
from app.shared.schemas.domain import SupportedLanguage


@pytest.mark.asyncio
async def test_saved_journey_progress_is_versioned_and_resumable() -> None:
    preview = await JourneyPreviewService(
        CatalogService(InMemoryCatalogRepository())
    ).create_preview("srv_birth_certificate_copy", SupportedLanguage.ENGLISH)
    owner = uuid4()
    now = datetime.now(UTC)
    saved = SavedJourney(
        journey_id="journey-one",
        owner_id=owner,
        preview=preview,
        created_at=now,
        updated_at=now,
    )
    repository = InMemorySavedJourneyRepository()
    repository.create(saved)

    updated = repository.update(
        owner,
        saved.journey_id,
        JourneyProgressPatch(
            expected_version=1,
            completed_step_numbers=(1,),
            checked_document_ids=(),
        ),
    )

    assert updated.version == 2
    assert updated.completed_step_numbers == (1,)
    assert repository.get(owner, saved.journey_id) == updated
    with pytest.raises(ResourceConflictError):
        repository.update(
            owner,
            saved.journey_id,
            JourneyProgressPatch(
                expected_version=1,
                completed_step_numbers=(),
                checked_document_ids=(),
            ),
        )


def test_saved_journey_cannot_be_read_or_updated_by_another_owner() -> None:
    owner = uuid4()
    saved = SavedJourney(
        journey_id="private-journey",
        owner_id=owner,
        preview=JourneyPreview(
            preview_id="p",
            service={
                "service_id": "s",
                "department_id": "d",
                "department_name": "Department",
                "title": "Title",
                "description": "Description",
                "record_version": 1,
                "verification_status": "unverified",
                "is_demo": True,
            },
            steps=(),
            required_documents=(),
            selected_language="en",
            fallback_applied=False,
            provenance={
                "source_name": "Prototype",
                "source_url": None,
                "last_reviewed_date": "2026-12-01",
                "review_due_date": None,
                "verification_status": "unverified",
                "source_references": (),
            },
            is_demo=True,
            disclaimer="Demo",
            missing_information=(),
        ),
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    repository = InMemorySavedJourneyRepository()
    repository.create(saved)
    other_owner = uuid4()
    assert repository.get(other_owner, saved.journey_id) is None
    with pytest.raises(ResourceNotFoundError):
        repository.update(
            other_owner,
            saved.journey_id,
            JourneyProgressPatch(
                expected_version=1,
                completed_step_numbers=(),
                checked_document_ids=(),
            ),
        )
