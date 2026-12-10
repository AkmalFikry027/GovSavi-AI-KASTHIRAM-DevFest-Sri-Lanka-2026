"""Firestore Emulator coverage for transactional application draft operations."""

import os
from collections.abc import Generator
from typing import Any
from uuid import uuid4

import pytest

from app.core.config.settings import Settings
from app.core.exceptions import InvalidRequestError
from app.db.firestore import FirestoreClientProvider
from app.modules.applications.firestore_repository import (
    COLLECTION,
    FirestoreApplicationDraftRepository,
)
from app.modules.applications.models import (
    ApplicationDraft,
    DraftActivityEvent,
    DraftActivityType,
)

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
        client.collection(COLLECTION).document(suffix).delete()
        client.collection(COLLECTION).document(f"{suffix}_delete").delete()
        provider.close()


def test_firestore_draft_create_update_owner_isolation_and_delete(draft_emulator):
    repository, _, draft_id = draft_emulator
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
    assert repository.list(owner) == (updated,)
    with pytest.raises(InvalidRequestError):
        repository.delete(owner, draft_id, expected_version=2)

    deletable = draft.model_copy(update={"draft_id": f"{draft_id}_delete"})
    repository.create(deletable)
    repository.delete(owner, deletable.draft_id, expected_version=1)
    assert repository.get(owner, deletable.draft_id) is None
