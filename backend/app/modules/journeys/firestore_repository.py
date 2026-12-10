"""Firestore storage for citizen journey progress with transactional version checks."""

from datetime import UTC, datetime
from typing import Any, cast

from google.cloud.firestore_v1.transaction import transactional

from app.core.exceptions import (
    ResourceConflictError,
    ResourceNotFoundError,
    ServiceUnavailableError,
)
from app.db.firestore import FirestoreClientProvider
from app.modules.journeys.saved_models import (
    JourneyProgressPatch,
    JourneyProgressStatus,
    SavedJourney,
)
from app.shared.schemas.domain import CitizenID

COLLECTION = "citizen_journeys"


class FirestoreSavedJourneyRepository:
    def __init__(self, provider: FirestoreClientProvider) -> None:
        self._provider = provider

    def _collection(self) -> Any:
        try:
            return self._provider.get_client().collection(COLLECTION)
        except Exception:
            raise ServiceUnavailableError() from None

    def create(self, journey: SavedJourney) -> SavedJourney:
        try:
            self._collection().document(journey.journey_id).create(journey.model_dump(mode="json"))
            return journey
        except Exception:
            raise ServiceUnavailableError() from None

    def get(self, owner_id: CitizenID, journey_id: str) -> SavedJourney | None:
        try:
            snapshot = self._collection().document(journey_id).get()
            if not snapshot.exists:
                return None
            data = snapshot.to_dict()
            if data is None or str(data.get("owner_id")) != str(owner_id):
                return None
            return SavedJourney.model_validate(data)
        except Exception:
            raise ServiceUnavailableError() from None

    def list(self, owner_id: CitizenID) -> tuple[SavedJourney, ...]:
        try:
            rows = (
                self._collection()
                .where("owner_id", "==", str(owner_id))
                .order_by("created_at")
                .limit(100)
                .stream()
            )
            return tuple(SavedJourney.model_validate(row.to_dict()) for row in rows)
        except Exception:
            raise ServiceUnavailableError() from None

    def update(
        self, owner_id: CitizenID, journey_id: str, patch: JourneyProgressPatch
    ) -> SavedJourney:
        try:
            from app.core.exceptions import InvalidRequestError

            client = self._provider.get_client()
            reference = client.collection(COLLECTION).document(journey_id)
            transaction = client.transaction()

            @transactional
            def apply(tx: Any) -> SavedJourney:
                snapshot = reference.get(transaction=tx)
                data = snapshot.to_dict() if snapshot.exists else None
                if data is None or str(data.get("owner_id")) != str(owner_id):
                    raise ResourceNotFoundError()
                item = SavedJourney.model_validate(data)
                if item.version != patch.expected_version:
                    raise ResourceConflictError()
                steps = set(patch.completed_step_numbers)
                documents = set(patch.checked_document_ids)
                if not steps <= {s.step_number for s in item.preview.steps} or not documents <= {
                    d.document_id for d in item.preview.required_documents
                }:
                    raise InvalidRequestError()
                complete = bool(item.preview.steps) and steps == {
                    s.step_number for s in item.preview.steps
                }
                state = (
                    JourneyProgressStatus.COMPLETED
                    if complete
                    else JourneyProgressStatus.IN_PROGRESS
                    if steps or documents
                    else JourneyProgressStatus.NOT_STARTED
                )
                updated = item.model_copy(
                    update={
                        "completed_step_numbers": tuple(sorted(steps)),
                        "checked_document_ids": tuple(sorted(documents)),
                        "status": state,
                        "version": item.version + 1,
                        "updated_at": datetime.now(UTC),
                    }
                )
                tx.set(reference, updated.model_dump(mode="json"))
                return updated

            return cast(SavedJourney, apply(transaction))
        except (ResourceConflictError, ResourceNotFoundError, InvalidRequestError):
            raise
        except Exception:
            raise ServiceUnavailableError() from None
