from uuid import uuid4

import pytest

from app.core.exceptions import InvalidRequestError, ResourceConflictError, ResourceNotFoundError
from app.modules.applications.models import DraftStatus
from app.modules.applications.repository import InMemoryApplicationDraftRepository
from app.modules.applications.service import ApplicationDraftService
from app.modules.forms.service import FormService
from app.shared.schemas.domain import SupportedLanguage


def _service() -> ApplicationDraftService:
    return ApplicationDraftService(InMemoryApplicationDraftRepository(), FormService())


def test_draft_create_update_resume_and_version_conflict() -> None:
    service = _service()
    owner = uuid4()
    draft = service.create(
        owner,
        "passport_demo",
        1,
        SupportedLanguage.ENGLISH,
        {"application_type": "first"},
    )

    assert draft.version == 1
    assert len(draft.activity) == 1
    assert "answers" not in draft.activity[0].model_dump()
    updated = service.update(
        owner,
        draft.draft_id,
        expected_version=1,
        answers={"application_type": "first", "urgent_service": True},
        status=DraftStatus.IN_PROGRESS,
    )

    assert updated.version == 2
    assert updated.status is DraftStatus.IN_PROGRESS
    assert service.get(owner, draft.draft_id) == updated
    assert len(updated.activity) == 2
    with pytest.raises(ResourceConflictError):
        service.update(
            owner,
            draft.draft_id,
            expected_version=1,
            answers={},
            status=None,
        )


def test_draft_ownership_validation_and_eligible_deletion() -> None:
    service = _service()
    owner = uuid4()
    draft = service.create(
        owner,
        "pension_demo",
        1,
        SupportedLanguage.SINHALA,
        {},
    )
    with pytest.raises(ResourceNotFoundError):
        service.get(uuid4(), draft.draft_id)
    with pytest.raises(ResourceNotFoundError):
        service.delete(uuid4(), draft.draft_id, expected_version=1)

    service.delete(owner, draft.draft_id, expected_version=1)
    assert service.list(owner) == ()


def test_in_progress_draft_cannot_be_deleted_or_reverted() -> None:
    service = _service()
    owner = uuid4()
    draft = service.create(
        owner,
        "passport_demo",
        1,
        SupportedLanguage.ENGLISH,
        {},
    )
    updated = service.update(
        owner,
        draft.draft_id,
        expected_version=1,
        answers={},
        status=DraftStatus.IN_PROGRESS,
    )
    with pytest.raises(InvalidRequestError):
        service.delete(owner, draft.draft_id, expected_version=updated.version)
    with pytest.raises(InvalidRequestError):
        service.update(
            owner,
            draft.draft_id,
            expected_version=updated.version,
            answers={},
            status=DraftStatus.DRAFT,
        )


def test_draft_mutations_enqueue_deterministic_notification_events_atomically() -> None:
    repository = InMemoryApplicationDraftRepository()
    service = ApplicationDraftService(repository, FormService())
    owner = uuid4()
    draft = service.create(owner, "passport_demo", 1, SupportedLanguage.TAMIL, {})
    assert [event.kind.value for event in repository.outbox_events()] == ["draft_created"]

    service.update(
        owner,
        draft.draft_id,
        expected_version=1,
        answers={"application_type": "first"},
        status=DraftStatus.IN_PROGRESS,
    )
    event_ids_before_conflict = {event.event_id for event in repository.outbox_events()}
    with pytest.raises(ResourceConflictError):
        service.update(
            owner,
            draft.draft_id,
            expected_version=1,
            answers={},
            status=None,
        )

    events = repository.outbox_events()
    assert [event.kind.value for event in events] == ["draft_created", "draft_updated"]
    assert len({event.event_id for event in events}) == 2
    assert {event.event_id for event in events} == event_ids_before_conflict
    assert all(event.draft_id == draft.draft_id for event in events)
