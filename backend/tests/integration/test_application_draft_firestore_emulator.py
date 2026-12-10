"""Firestore Emulator coverage for transactional application draft operations."""

import os
from collections.abc import Generator
from typing import Any
from uuid import uuid4

import pytest
from google.cloud.firestore_v1.base_query import FieldFilter

from app.core.config.settings import Settings
from app.core.exceptions import InvalidRequestError, ResourceConflictError
from app.db.firestore import FirestoreClientProvider
from app.modules.applications.firestore_repository import (
    COLLECTION,
    OUTBOX_COLLECTION,
    FirestoreApplicationDraftRepository,
)
from app.modules.applications.models import (
    ApplicationDraft,
    DraftActivityEvent,
    DraftActivityType,
    DraftDocumentProgress,
    DraftStatus,
    ReviewConfirmation,
)
from app.modules.documents.models import DocumentChecklistStatus
from app.modules.submission.models import SimulatedSubmissionStatus

pytestmark = pytest.mark.integration
PROJECT_ID = "demo-govsavi-step11"
FIRESTORE_HOST = "127.0.0.1:18180"


@pytest.fixture
def draft_emulator() -> Generator[tuple[FirestoreApplicationDraftRepository, Any, str], None, None]:
    if os.environ.get("GOVSAVI_RUN_FIREBASE_EMULATOR_TESTS") != "1":
        pytest.skip("Run scripts/test_firebase_emulators.sh for Firestore Emulator coverage")
    if (
        os.environ.get("GOOGLE_CLOUD_PROJECT") != PROJECT_ID
        or os.environ.get("FIRESTORE_EMULATOR_HOST") != FIRESTORE_HOST
    ):
        pytest.fail("Draft emulator tests require the fixed demo project and localhost")
    settings = Settings(
        _env_file=None,
        app_env="testing",
        firebase_project_id=PROJECT_ID,
        google_cloud_project=PROJECT_ID,
        firestore_emulator_host=FIRESTORE_HOST,
    )
    provider = FirestoreClientProvider(settings)
    client = provider.get_client()
    suffix = uuid4().hex
    try:
        yield FirestoreApplicationDraftRepository(provider), client, suffix
    finally:
        for draft_id in (suffix, f"{suffix}_delete"):
            events = client.collection(OUTBOX_COLLECTION).where(
                filter=FieldFilter("draft_id", "==", draft_id)
            )
            for event in events.stream():
                event.reference.delete()
        client.collection(COLLECTION).document(suffix).delete()
        client.collection(COLLECTION).document(f"{suffix}_delete").delete()
        client.collection("simulated_submissions").document(suffix).delete()
        provider.close()


def test_firestore_draft_create_update_owner_isolation_and_delete(draft_emulator):
    repository, client, draft_id = draft_emulator
    from datetime import UTC, datetime

    from app.shared.schemas.domain import SupportedLanguage

    owner = uuid4()
    now = datetime.now(UTC)
    draft = ApplicationDraft(
        draft_id=draft_id,
        owner_id=owner,
        template_id="passport_demo",
        template_version=1,
        language=SupportedLanguage.ENGLISH,
        answers={},
        activity=(
            DraftActivityEvent(
                event_id=uuid4().hex,
                activity_type=DraftActivityType.CREATED,
                version=1,
                occurred_at=now,
            ),
        ),
        created_at=now,
        updated_at=now,
    )
    repository.create(draft)
    outbox = client.collection(OUTBOX_COLLECTION).where(
        filter=FieldFilter("draft_id", "==", draft_id)
    )
    assert [row.to_dict()["kind"] for row in outbox.stream()] == ["draft_created"]
    assert repository.get(owner, draft_id) == draft
    assert repository.get(uuid4(), draft_id) is None

    updated = repository.update(
        owner,
        draft_id,
        expected_version=1,
        answers={"application_type": "first"},
        status="in_progress",
    )
    assert updated.version == 2
    assert {row.to_dict()["kind"] for row in outbox.stream()} == {
        "draft_created",
        "draft_updated",
    }
    with pytest.raises(ResourceConflictError):
        repository.update(
            owner,
            draft_id,
            expected_version=1,
            answers={"application_type": "stale"},
            status=None,
        )
    assert {row.to_dict()["kind"] for row in outbox.stream()} == {
        "draft_created",
        "draft_updated",
    }
    assert repository.list(owner) == (updated,)
    document_updated = repository.update_document_progress(
        owner,
        draft_id,
        expected_version=updated.version,
        document_progress=(
            DraftDocumentProgress(
                document_id="doc_demo",
                status=DocumentChecklistStatus.CHECKED,
            ),
        ),
    )
    confirmed = repository.confirm_review(
        owner,
        draft_id,
        expected_version=document_updated.version,
        catalogue_version=1,
    )
    assert confirmed.review_confirmation is not None
    assert confirmed.review_confirmation.confirmed_version == confirmed.version
    invalidated = repository.update(
        owner,
        draft_id,
        expected_version=confirmed.version,
        answers={"application_type": "first"},
        status=DraftStatus.IN_PROGRESS.value,
    )
    assert invalidated.review_confirmation is None
    with pytest.raises(InvalidRequestError):
        repository.delete(owner, draft_id, expected_version=invalidated.version)

    deletable = draft.model_copy(update={"draft_id": f"{draft_id}_delete"})
    repository.create(deletable)
    repository.delete(owner, deletable.draft_id, expected_version=1)
    assert repository.get(owner, deletable.draft_id) is None
    deleted_events = client.collection(OUTBOX_COLLECTION).where(
        filter=FieldFilter("draft_id", "==", deletable.draft_id)
    )
    assert {row.to_dict()["kind"] for row in deleted_events.stream()} == {
        "draft_created",
        "draft_deleted",
    }


def test_firestore_simulated_submission_is_atomic_and_idempotent(draft_emulator):
    from datetime import UTC, datetime
    from hashlib import sha256

    from app.core.exceptions import InvalidRequestError, ResourceConflictError
    from app.shared.schemas.domain import SupportedLanguage

    repository, client, draft_id = draft_emulator
    owner = uuid4()
    now = datetime.now(UTC)
    draft = ApplicationDraft(
        draft_id=draft_id,
        owner_id=owner,
        template_id="passport_demo",
        template_version=1,
        language=SupportedLanguage.ENGLISH,
        answers={"application_type": "first", "urgent_service": False},
        status=DraftStatus.IN_PROGRESS,
        version=2,
        activity=(
            DraftActivityEvent(
                event_id=uuid4().hex,
                activity_type=DraftActivityType.CREATED,
                version=1,
                occurred_at=now,
            ),
        ),
        review_confirmation=ReviewConfirmation(
            confirmation_id=uuid4().hex,
            confirmed_version=2,
            confirmed_catalogue_version=1,
            confirmed_at=now,
        ),
        created_at=now,
        updated_at=now,
    )
    repository.create(draft)
    key_hash = sha256(b"emulator-idempotency-key").hexdigest()

    receipt = repository.submit_simulated(
        owner,
        draft_id,
        expected_version=2,
        idempotency_key_hash=key_hash,
        service_id="srv_passport_ordinary",
    )
    replay = repository.submit_simulated(
        owner,
        draft_id,
        expected_version=2,
        idempotency_key_hash=key_hash,
        service_id="srv_passport_ordinary",
    )

    assert replay.receipt_id == receipt.receipt_id
    submission_events = client.collection(OUTBOX_COLLECTION).where(
        filter=FieldFilter("draft_id", "==", draft_id)
    )
    assert [row.to_dict()["kind"] for row in submission_events.stream()].count(
        "submission_received"
    ) == 1
    submitted = repository.get(owner, draft_id)
    assert submitted is not None
    assert submitted.status is DraftStatus.SUBMITTED_SIMULATED
    assert submitted.version == 3
    assert repository.get_submission(owner, draft_id) == receipt
    assert repository.get_submission(uuid4(), draft_id) is None
    assert repository.list_submissions(owner) == (receipt,)
    with pytest.raises(ResourceConflictError):
        repository.submit_simulated(
            owner,
            draft_id,
            expected_version=2,
            idempotency_key_hash=sha256(b"different-idempotency-key").hexdigest(),
            service_id="srv_passport_ordinary",
        )
    cancelled = repository.update_submission_status(
        owner,
        draft_id,
        expected_version=2,
        status=SimulatedSubmissionStatus.CANCELLED,
    )
    assert cancelled.status is SimulatedSubmissionStatus.CANCELLED
    assert [row.to_dict()["kind"] for row in submission_events.stream()].count(
        "submission_cancelled"
    ) == 1
    with pytest.raises(InvalidRequestError):
        repository.update_submission_status(
            owner,
            draft_id,
            expected_version=2,
            status=SimulatedSubmissionStatus.IN_PROGRESS,
        )
