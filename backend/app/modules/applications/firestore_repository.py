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
    DraftDocumentProgress,
    DraftStatus,
    ReviewConfirmation,
)
from app.modules.applications.repository import ApplicationDraftRepository
from app.modules.notifications.models import NotificationKind
from app.modules.notifications.outbox import firestore_event_data, make_outbox_event
from app.modules.submission.models import (
    SimulatedReceipt,
    SimulatedSubmissionStatus,
    SubmissionActivity,
    SubmissionActivityType,
)
from app.shared.schemas.domain import CitizenID

COLLECTION = "application_drafts"
PAGE_LIMIT = 100
OUTBOX_COLLECTION = "notification_outbox"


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
            client = self._provider.get_client()
            reference = client.collection(COLLECTION).document(draft.draft_id)
            event = make_outbox_event(
                draft.owner_id,
                draft.draft_id,
                NotificationKind.DRAFT_CREATED,
                draft.language,
                str(draft.version),
                now=draft.created_at,
            )
            outbox_reference = client.collection(OUTBOX_COLLECTION).document(event.event_id)
            transaction = client.transaction()

            @transactional
            def apply(tx: Any) -> None:
                tx.create(reference, draft.model_dump(mode="json"))
                tx.create(outbox_reference, firestore_event_data(event))

            apply(transaction)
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
                if (
                    item.status is DraftStatus.SUBMITTED_SIMULATED
                    or next_status is DraftStatus.SUBMITTED_SIMULATED
                ):
                    raise InvalidRequestError()
                if item.status is DraftStatus.IN_PROGRESS and next_status is DraftStatus.DRAFT:
                    raise InvalidRequestError()
                now = datetime.now(UTC)
                version = item.version + 1
                updated = item.model_copy(
                    update={
                        "answers": answers,
                        "status": next_status,
                        "review_confirmation": None,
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
                self._enqueue_event(
                    tx, client, updated, NotificationKind.DRAFT_UPDATED, str(version), now
                )
                return updated

            return cast(ApplicationDraft, apply(transaction))
        except (InvalidRequestError, ResourceConflictError, ResourceNotFoundError):
            raise
        except Exception:
            raise ServiceUnavailableError() from None

    def update_document_progress(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        document_progress: tuple[DraftDocumentProgress, ...],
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
                if item.status is DraftStatus.SUBMITTED_SIMULATED:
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
                tx.set(reference, updated.model_dump(mode="json"))
                self._enqueue_event(
                    tx, client, updated, NotificationKind.DOCUMENTS_UPDATED, str(version), now
                )
                return updated

            return cast(ApplicationDraft, apply(transaction))
        except (ResourceConflictError, ResourceNotFoundError):
            raise
        except Exception:
            raise ServiceUnavailableError() from None

    def confirm_review(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        catalogue_version: int,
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
                if item.status is DraftStatus.SUBMITTED_SIMULATED:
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
                tx.set(reference, updated.model_dump(mode="json"))
                self._enqueue_event(
                    tx, client, updated, NotificationKind.REVIEW_CONFIRMED, str(version), now
                )
                return updated

            return cast(ApplicationDraft, apply(transaction))
        except (ResourceConflictError, ResourceNotFoundError):
            raise
        except Exception:
            raise ServiceUnavailableError() from None

    def submit_simulated(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        idempotency_key_hash: str,
        service_id: str,
    ) -> SimulatedReceipt:
        try:
            client = self._provider.get_client()
            reference = client.collection(COLLECTION).document(draft_id)
            submission_reference = client.collection("simulated_submissions").document(draft_id)
            transaction = client.transaction()

            @transactional
            def apply(tx: Any) -> SimulatedReceipt:
                snapshot = reference.get(transaction=tx)
                data = snapshot.to_dict() if snapshot.exists else None
                if data is None or str(data.get("owner_id")) != str(owner_id):
                    raise ResourceNotFoundError()
                existing_snapshot = submission_reference.get(transaction=tx)
                existing_data = existing_snapshot.to_dict() if existing_snapshot.exists else None
                if existing_data is not None:
                    existing = SimulatedReceipt.model_validate(existing_data)
                    if existing.idempotency_key_hash == idempotency_key_hash:
                        return existing
                    raise ResourceConflictError()
                item = ApplicationDraft.model_validate(data)
                if item.version != expected_version:
                    raise ResourceConflictError()
                if (
                    item.review_confirmation is None
                    or item.review_confirmation.confirmed_version != item.version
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
                updated = item.model_copy(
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
                tx.set(reference, updated.model_dump(mode="json"))
                tx.create(submission_reference, receipt.model_dump(mode="json"))
                self._enqueue_event(
                    tx,
                    client,
                    updated,
                    NotificationKind.SUBMISSION_RECEIVED,
                    receipt.receipt_id,
                    now,
                )
                return receipt

            return cast(SimulatedReceipt, apply(transaction))
        except (InvalidRequestError, ResourceConflictError, ResourceNotFoundError):
            raise
        except Exception:
            raise ServiceUnavailableError() from None

    def get_submission(self, owner_id: CitizenID, draft_id: str) -> SimulatedReceipt | None:
        try:
            snapshot = (
                self._provider.get_client()
                .collection("simulated_submissions")
                .document(draft_id)
                .get()
            )
            data = snapshot.to_dict() if snapshot.exists else None
            if data is None or str(data.get("owner_id")) != str(owner_id):
                return None
            return SimulatedReceipt.model_validate(data)
        except Exception:
            raise ServiceUnavailableError() from None

    def list_submissions(self, owner_id: CitizenID) -> tuple[SimulatedReceipt, ...]:
        try:
            rows = (
                self._provider.get_client()
                .collection("simulated_submissions")
                .where(filter=FieldFilter("owner_id", "==", str(owner_id)))
                .order_by("created_at", direction="DESCENDING")
                .limit(PAGE_LIMIT)
                .stream()
            )
            return tuple(SimulatedReceipt.model_validate(row.to_dict()) for row in rows)
        except Exception:
            raise ServiceUnavailableError() from None

    def update_submission_status(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        status: SimulatedSubmissionStatus,
    ) -> SimulatedReceipt:
        try:
            client = self._provider.get_client()
            reference = client.collection("simulated_submissions").document(draft_id)
            transaction = client.transaction()

            @transactional
            def apply(tx: Any) -> SimulatedReceipt:
                snapshot = reference.get(transaction=tx)
                data = snapshot.to_dict() if snapshot.exists else None
                if data is None or str(data.get("owner_id")) != str(owner_id):
                    raise ResourceNotFoundError()
                item = SimulatedReceipt.model_validate(data)
                if item.submitted_draft_version != expected_version:
                    raise ResourceConflictError()
                if item.status is not SimulatedSubmissionStatus.RECEIVED or status not in {
                    SimulatedSubmissionStatus.CANCELLED,
                    SimulatedSubmissionStatus.IN_PROGRESS,
                }:
                    raise InvalidRequestError()
                now = datetime.now(UTC)
                event_type = (
                    SubmissionActivityType.CANCELLED
                    if status is SimulatedSubmissionStatus.CANCELLED
                    else SubmissionActivityType.STATUS_UPDATED
                )
                updated = item.model_copy(
                    update={
                        "status": status,
                        "updated_at": now,
                        "activity": (
                            *item.activity[-49:],
                            SubmissionActivity(
                                event_id=str(uuid4()),
                                event_type=event_type,
                                occurred_at=now,
                            ),
                        ),
                    }
                )
                tx.set(reference, updated.model_dump(mode="json"))
                if status is SimulatedSubmissionStatus.CANCELLED:
                    event = make_outbox_event(
                        CitizenID(item.owner_id),
                        item.draft_id,
                        NotificationKind.SUBMISSION_CANCELLED,
                        item.language,
                        updated.updated_at.isoformat(),
                        now=now,
                    )
                    tx.create(
                        client.collection(OUTBOX_COLLECTION).document(event.event_id),
                        firestore_event_data(event),
                    )
                return updated

            return cast(SimulatedReceipt, apply(transaction))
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
                event = make_outbox_event(
                    item.owner_id,
                    item.draft_id,
                    NotificationKind.DRAFT_DELETED,
                    item.language,
                    f"deleted:{expected_version}",
                    now=item.updated_at,
                )
                tx.create(
                    client.collection(OUTBOX_COLLECTION).document(event.event_id),
                    firestore_event_data(event),
                )
                tx.delete(reference)

            apply(transaction)
        except (InvalidRequestError, ResourceConflictError, ResourceNotFoundError):
            raise
        except Exception:
            raise ServiceUnavailableError() from None

    @staticmethod
    def _enqueue_event(
        tx: Any,
        client: Any,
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
        tx.create(
            client.collection(OUTBOX_COLLECTION).document(event.event_id),
            firestore_event_data(event),
        )
