"""Transactional persistence contract for application drafts."""

from datetime import datetime
from typing import Protocol

from app.modules.applications.models import ApplicationDraft, DraftDocumentProgress
from app.modules.notifications.models import NotificationKind
from app.modules.notifications.outbox import NotificationOutboxEvent, make_outbox_event
from app.modules.submission.models import SimulatedReceipt, SimulatedSubmissionStatus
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
    def update_document_progress(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        document_progress: tuple[DraftDocumentProgress, ...],
    ) -> ApplicationDraft: ...
    def confirm_review(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        catalogue_version: int,
    ) -> ApplicationDraft: ...
    def submit_simulated(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        idempotency_key_hash: str,
        service_id: str,
    ) -> SimulatedReceipt: ...
    def get_submission(self, owner_id: CitizenID, draft_id: str) -> SimulatedReceipt | None: ...
    def list_submissions(self, owner_id: CitizenID) -> tuple[SimulatedReceipt, ...]: ...
    def update_submission_status(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        status: SimulatedSubmissionStatus,
    ) -> SimulatedReceipt: ...
    def delete(self, owner_id: CitizenID, draft_id: str, *, expected_version: int) -> None: ...


class InMemoryApplicationDraftRepository:
    def __init__(self) -> None:
        from threading import RLock

        self._records: dict[str, ApplicationDraft] = {}
        self._submissions: dict[str, SimulatedReceipt] = {}
        self._outbox: dict[str, NotificationOutboxEvent] = {}
        self._lock = RLock()

    def create(self, draft: ApplicationDraft) -> ApplicationDraft:
        from app.core.exceptions import ResourceConflictError

        with self._lock:
            if draft.draft_id in self._records:
                raise ResourceConflictError()
            self._records[draft.draft_id] = draft
            self._enqueue_event(
                draft, NotificationKind.DRAFT_CREATED, str(draft.version), draft.created_at
            )
        return draft

    def _enqueue_event(
        self,
        draft: ApplicationDraft,
        kind: NotificationKind,
        version_key: str,
        occurred_at: datetime,
    ) -> None:
        event = make_outbox_event(
            draft.owner_id,
            draft.draft_id,
            kind,
            draft.language,
            version_key,
            now=occurred_at,
        )
        self._outbox.setdefault(event.event_id, event)

    def outbox_events(self) -> tuple[NotificationOutboxEvent, ...]:
        """Expose a snapshot for tests and local operational inspection."""
        with self._lock:
            return tuple(self._outbox.values())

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
            if (
                item.status is DraftStatus.SUBMITTED_SIMULATED
                or next_status is DraftStatus.SUBMITTED_SIMULATED
            ):
                from app.core.exceptions import InvalidRequestError

                raise InvalidRequestError()
            if item.status is DraftStatus.IN_PROGRESS and next_status is DraftStatus.DRAFT:
                from app.core.exceptions import InvalidRequestError

                raise InvalidRequestError()
            occurred_at = datetime.now(UTC)
            updated = item.model_copy(
                update={
                    "answers": answers,
                    "status": next_status,
                    "review_confirmation": None,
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
            self._enqueue_event(
                updated, NotificationKind.DRAFT_UPDATED, str(next_version), occurred_at
            )
            return updated

    def update_document_progress(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        document_progress: tuple[DraftDocumentProgress, ...],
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
            if item.status is DraftStatus.SUBMITTED_SIMULATED:
                from app.core.exceptions import InvalidRequestError

                raise InvalidRequestError()
            version = item.version + 1
            now = datetime.now(UTC)
            updated = item.model_copy(
                update={
                    "document_progress": document_progress,
                    "review_confirmation": None,
                    "version": version,
                    "updated_at": now,
                    "activity": (
                        *item.activity[-49:],
                        DraftActivityEvent(
                            event_id=str(uuid4()),
                            activity_type=DraftActivityType.DOCUMENT_UPDATED,
                            version=version,
                            occurred_at=now,
                        ),
                    ),
                }
            )
            self._records[draft_id] = updated
            self._enqueue_event(updated, NotificationKind.DOCUMENTS_UPDATED, str(version), now)
            return updated

    def confirm_review(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        catalogue_version: int,
    ) -> ApplicationDraft:
        from datetime import UTC, datetime
        from uuid import uuid4

        from app.core.exceptions import ResourceConflictError, ResourceNotFoundError
        from app.modules.applications.models import (
            DraftActivityEvent,
            DraftActivityType,
            DraftStatus,
            ReviewConfirmation,
        )

        with self._lock:
            item = self._records.get(draft_id)
            if item is None or item.owner_id != owner_id:
                raise ResourceNotFoundError()
            if item.version != expected_version:
                raise ResourceConflictError()
            if item.status is DraftStatus.SUBMITTED_SIMULATED:
                from app.core.exceptions import InvalidRequestError

                raise InvalidRequestError()
            version = item.version + 1
            now = datetime.now(UTC)
            updated = item.model_copy(
                update={
                    "version": version,
                    "updated_at": now,
                    "review_confirmation": ReviewConfirmation(
                        confirmation_id=str(uuid4()),
                        confirmed_version=version,
                        confirmed_catalogue_version=catalogue_version,
                        confirmed_at=now,
                    ),
                    "activity": (
                        *item.activity[-49:],
                        DraftActivityEvent(
                            event_id=str(uuid4()),
                            activity_type=DraftActivityType.REVIEW_CONFIRMED,
                            version=version,
                            occurred_at=now,
                        ),
                    ),
                }
            )
            self._records[draft_id] = updated
            self._enqueue_event(updated, NotificationKind.REVIEW_CONFIRMED, str(version), now)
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
            self._enqueue_event(
                item, NotificationKind.DRAFT_DELETED, f"deleted:{expected_version}", item.updated_at
            )
            del self._records[draft_id]

    def submit_simulated(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        idempotency_key_hash: str,
        service_id: str,
    ) -> SimulatedReceipt:
        from datetime import UTC, datetime
        from uuid import uuid4

        from app.core.exceptions import (
            InvalidRequestError,
            ResourceConflictError,
            ResourceNotFoundError,
        )
        from app.modules.applications.models import (
            DraftActivityEvent,
            DraftActivityType,
            DraftStatus,
        )
        from app.modules.submission.models import (
            SimulatedReceipt,
            SubmissionActivity,
            SubmissionActivityType,
        )

        with self._lock:
            item = self._records.get(draft_id)
            if item is None or item.owner_id != owner_id:
                raise ResourceNotFoundError()
            previous = self._submissions.get(draft_id)
            if previous is not None:
                if previous.idempotency_key_hash == idempotency_key_hash:
                    return previous
                raise ResourceConflictError()
            if item.version != expected_version:
                raise ResourceConflictError()
            confirmation = item.review_confirmation
            if (
                confirmation is None
                or confirmation.confirmed_version != item.version
                or item.status is DraftStatus.SUBMITTED_SIMULATED
            ):
                raise InvalidRequestError()
            now = datetime.now(UTC)
            receipt = SimulatedReceipt(
                receipt_id=str(uuid4()),
                draft_id=draft_id,
                owner_id=str(owner_id),
                service_id=service_id,
                template_id=item.template_id,
                template_version=item.template_version,
                language=item.language,
                submitted_draft_version=item.version,
                idempotency_key_hash=idempotency_key_hash,
                activity=(
                    SubmissionActivity(
                        event_id=str(uuid4()),
                        event_type=SubmissionActivityType.RECEIVED,
                        occurred_at=now,
                    ),
                ),
                created_at=now,
                updated_at=now,
            )
            version = item.version + 1
            submitted = item.model_copy(
                update={
                    "status": DraftStatus.SUBMITTED_SIMULATED,
                    "version": version,
                    "updated_at": now,
                    "activity": (
                        *item.activity[-49:],
                        DraftActivityEvent(
                            event_id=str(uuid4()),
                            activity_type=DraftActivityType.SUBMITTED_SIMULATED,
                            version=version,
                            occurred_at=now,
                        ),
                    ),
                }
            )
            self._records[draft_id] = submitted
            self._submissions[draft_id] = receipt
            self._enqueue_event(
                submitted,
                NotificationKind.SUBMISSION_RECEIVED,
                receipt.receipt_id,
                now,
            )
            return receipt

    def get_submission(self, owner_id: CitizenID, draft_id: str) -> SimulatedReceipt | None:
        with self._lock:
            receipt = self._submissions.get(draft_id)
        return receipt if receipt is not None and receipt.owner_id == str(owner_id) else None

    def list_submissions(self, owner_id: CitizenID) -> tuple[SimulatedReceipt, ...]:
        with self._lock:
            receipts = [
                receipt
                for receipt in self._submissions.values()
                if receipt.owner_id == str(owner_id)
            ]
        return tuple(sorted(receipts, key=lambda item: item.created_at, reverse=True)[:100])

    def update_submission_status(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        status: SimulatedSubmissionStatus,
    ) -> SimulatedReceipt:
        from datetime import UTC, datetime
        from uuid import uuid4

        from app.core.exceptions import (
            InvalidRequestError,
            ResourceConflictError,
            ResourceNotFoundError,
        )
        from app.modules.submission.models import SubmissionActivity, SubmissionActivityType

        with self._lock:
            receipt = self._submissions.get(draft_id)
            if receipt is None or receipt.owner_id != str(owner_id):
                raise ResourceNotFoundError()
            if receipt.submitted_draft_version != expected_version:
                raise ResourceConflictError()
            if receipt.status is not SimulatedSubmissionStatus.RECEIVED or status not in {
                SimulatedSubmissionStatus.IN_PROGRESS,
                SimulatedSubmissionStatus.CANCELLED,
            }:
                raise InvalidRequestError()
            now = datetime.now(UTC)
            event_type = (
                SubmissionActivityType.CANCELLED
                if status is SimulatedSubmissionStatus.CANCELLED
                else SubmissionActivityType.STATUS_UPDATED
            )
            updated = receipt.model_copy(
                update={
                    "status": status,
                    "updated_at": now,
                    "activity": (
                        *receipt.activity[-49:],
                        SubmissionActivity(
                            event_id=str(uuid4()), event_type=event_type, occurred_at=now
                        ),
                    ),
                }
            )
            self._submissions[draft_id] = updated
            if status is SimulatedSubmissionStatus.CANCELLED:
                self._outbox_event_for_receipt(
                    updated, NotificationKind.SUBMISSION_CANCELLED, updated.updated_at.isoformat()
                )
            return updated

    def _outbox_event_for_receipt(
        self, receipt: SimulatedReceipt, kind: NotificationKind, version_key: str
    ) -> None:
        event = make_outbox_event(
            CitizenID(receipt.owner_id),
            receipt.draft_id,
            kind,
            receipt.language,
            version_key,
            now=receipt.updated_at,
        )
        self._outbox.setdefault(event.event_id, event)
