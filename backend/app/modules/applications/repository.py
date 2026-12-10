"""Transactional persistence contract for application drafts."""

from typing import Protocol

from app.modules.applications.models import ApplicationDraft
from app.shared.schemas.domain import CitizenID


class ApplicationDraftRepository(Protocol):
    def create(self, draft: ApplicationDraft) -> ApplicationDraft: ...
    def get(self, owner_id: CitizenID, draft_id: str) -> ApplicationDraft | None: ...
    def list(self, owner_id: CitizenID) -> tuple[ApplicationDraft, ...]: ...
    def update(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        answers: dict[str, str | int | float | bool | None],
        status: str | None,
    ) -> ApplicationDraft: ...
    def delete(self, owner_id: CitizenID, draft_id: str, *, expected_version: int) -> None: ...


class InMemoryApplicationDraftRepository:
    def __init__(self) -> None:
        from threading import RLock

        self._records: dict[str, ApplicationDraft] = {}
        self._lock = RLock()

    def create(self, draft: ApplicationDraft) -> ApplicationDraft:
        from app.core.exceptions import ResourceConflictError

        with self._lock:
            if draft.draft_id in self._records:
                raise ResourceConflictError()
            self._records[draft.draft_id] = draft
        return draft

    def get(self, owner_id: CitizenID, draft_id: str) -> ApplicationDraft | None:
        with self._lock:
            item = self._records.get(draft_id)
        return item if item is not None and item.owner_id == owner_id else None

    def list(self, owner_id: CitizenID) -> tuple[ApplicationDraft, ...]:
        with self._lock:
            items = [item for item in self._records.values() if item.owner_id == owner_id]
        return tuple(sorted(items, key=lambda item: item.created_at))

    def update(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        answers: dict[str, str | int | float | bool | None],
        status: str | None,
    ) -> ApplicationDraft:
        from datetime import UTC, datetime
        from uuid import uuid4

        from app.core.exceptions import ResourceConflictError, ResourceNotFoundError
        from app.modules.applications.models import (
            DraftActivityEvent,
            DraftActivityType,
            DraftStatus,
        )

        with self._lock:
            item = self._records.get(draft_id)
            if item is None or item.owner_id != owner_id:
                raise ResourceNotFoundError()
            if item.version != expected_version:
                raise ResourceConflictError()
            next_version = item.version + 1
            next_status = DraftStatus(status) if status is not None else item.status
            if item.status is DraftStatus.IN_PROGRESS and next_status is DraftStatus.DRAFT:
                from app.core.exceptions import InvalidRequestError

                raise InvalidRequestError()
            occurred_at = datetime.now(UTC)
            updated = item.model_copy(
                update={
                    "answers": answers,
                    "status": next_status,
                    "version": next_version,
                    "updated_at": occurred_at,
                    "activity": (
                        *item.activity[-49:],
                        DraftActivityEvent(
                            event_id=str(uuid4()),
                            activity_type=DraftActivityType.UPDATED,
                            version=next_version,
                            occurred_at=occurred_at,
                        ),
                    ),
                }
            )
            self._records[draft_id] = updated
            return updated

    def delete(self, owner_id: CitizenID, draft_id: str, *, expected_version: int) -> None:
        from app.core.exceptions import ResourceConflictError, ResourceNotFoundError
        from app.modules.applications.models import DraftStatus

        with self._lock:
            item = self._records.get(draft_id)
            if item is None or item.owner_id != owner_id:
                raise ResourceNotFoundError()
            if item.version != expected_version:
                raise ResourceConflictError()
            if item.status is not DraftStatus.DRAFT:
                from app.core.exceptions import InvalidRequestError

                raise InvalidRequestError()
            del self._records[draft_id]
