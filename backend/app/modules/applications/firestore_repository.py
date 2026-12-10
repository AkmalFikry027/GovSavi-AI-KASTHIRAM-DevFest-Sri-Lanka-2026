"""Firestore-backed application drafts with atomic version checks."""

from datetime import UTC, datetime
from typing import Any, cast
from uuid import uuid4

from google.api_core import exceptions as db_errors
from google.cloud.firestore_v1.base_query import FieldFilter
from google.cloud.firestore_v1.transaction import transactional

from app.core.exceptions import (
    InvalidRequestError,
    ResourceConflictError,
    ResourceNotFoundError,
    ServiceUnavailableError,
)
from app.db.firestore import FirestoreClientProvider
from app.modules.applications.models import (
    ApplicationDraft,
    DraftActivityEvent,
    DraftActivityType,
    DraftStatus,
)
from app.modules.applications.repository import ApplicationDraftRepository
from app.shared.schemas.domain import CitizenID

COLLECTION = "application_drafts"
PAGE_LIMIT = 100


class FirestoreApplicationDraftRepository(ApplicationDraftRepository):
    def __init__(self, provider: FirestoreClientProvider) -> None:
        self._provider = provider

    def _collection(self) -> Any:
        try:
            return self._provider.get_client().collection(COLLECTION)
        except Exception:
            raise ServiceUnavailableError() from None

    def create(self, draft: ApplicationDraft) -> ApplicationDraft:
        try:
            self._collection().document(draft.draft_id).create(draft.model_dump(mode="json"))
            return draft
        except db_errors.AlreadyExists:
            raise ResourceConflictError() from None
        except Exception:
            raise ServiceUnavailableError() from None

    def get(self, owner_id: CitizenID, draft_id: str) -> ApplicationDraft | None:
        try:
            snapshot = self._collection().document(draft_id).get()
            data = snapshot.to_dict() if snapshot.exists else None
            if data is None or str(data.get("owner_id")) != str(owner_id):
                return None
            return ApplicationDraft.model_validate(data)
        except Exception:
            raise ServiceUnavailableError() from None

    def list(self, owner_id: CitizenID) -> tuple[ApplicationDraft, ...]:
        try:
            rows = (
                self._collection()
                .where(filter=FieldFilter("owner_id", "==", str(owner_id)))
                .order_by("created_at")
                .limit(PAGE_LIMIT)
                .stream()
            )
            return tuple(ApplicationDraft.model_validate(row.to_dict()) for row in rows)
        except Exception:
            raise ServiceUnavailableError() from None

    def update(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        answers: dict[str, str | int | float | bool | None],
        status: str | None,
    ) -> ApplicationDraft:
        try:
            client = self._provider.get_client()
            reference = client.collection(COLLECTION).document(draft_id)
            transaction = client.transaction()

            @transactional
            def apply(tx: Any) -> ApplicationDraft:
                snapshot = reference.get(transaction=tx)
                data = snapshot.to_dict() if snapshot.exists else None
                if data is None or str(data.get("owner_id")) != str(owner_id):
                    raise ResourceNotFoundError()
                item = ApplicationDraft.model_validate(data)
                if item.version != expected_version:
                    raise ResourceConflictError()
                next_status = DraftStatus(status) if status is not None else item.status
                if item.status is DraftStatus.IN_PROGRESS and next_status is DraftStatus.DRAFT:
                    raise InvalidRequestError()
                now = datetime.now(UTC)
                version = item.version + 1
                updated = item.model_copy(
                    update={
                        "answers": answers,
                        "status": next_status,
                        "version": version,
                        "updated_at": now,
                        "activity": (
                            *item.activity[-49:],
                            DraftActivityEvent(
                                event_id=str(uuid4()),
                                activity_type=DraftActivityType.UPDATED,
                                version=version,
                                occurred_at=now,
                            ),
                        ),
                    }
                )
                tx.set(reference, updated.model_dump(mode="json"))
                return updated

            return cast(ApplicationDraft, apply(transaction))
        except (InvalidRequestError, ResourceConflictError, ResourceNotFoundError):
            raise
        except Exception:
            raise ServiceUnavailableError() from None

    def delete(self, owner_id: CitizenID, draft_id: str, *, expected_version: int) -> None:
        try:
            client = self._provider.get_client()
            reference = client.collection(COLLECTION).document(draft_id)
            transaction = client.transaction()

            @transactional
            def apply(tx: Any) -> None:
                snapshot = reference.get(transaction=tx)
                data = snapshot.to_dict() if snapshot.exists else None
                if data is None or str(data.get("owner_id")) != str(owner_id):
                    raise ResourceNotFoundError()
                item = ApplicationDraft.model_validate(data)
                if item.version != expected_version:
                    raise ResourceConflictError()
                if item.status is not DraftStatus.DRAFT:
                    raise InvalidRequestError()
                tx.delete(reference)

            apply(transaction)
        except (InvalidRequestError, ResourceConflictError, ResourceNotFoundError):
            raise
        except Exception:
            raise ServiceUnavailableError() from None
