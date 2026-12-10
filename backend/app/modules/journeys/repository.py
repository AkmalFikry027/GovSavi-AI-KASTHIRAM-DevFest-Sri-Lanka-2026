"""Persistence contracts for citizen saved journeys."""

from typing import Protocol

from app.modules.journeys.saved_models import JourneyProgressPatch, SavedJourney
from app.shared.schemas.domain import CitizenID


class SavedJourneyRepository(Protocol):
    def create(self, journey: SavedJourney) -> SavedJourney: ...
    def get(self, owner_id: CitizenID, journey_id: str) -> SavedJourney | None: ...
    def list(self, owner_id: CitizenID) -> tuple[SavedJourney, ...]: ...
    def update(
        self, owner_id: CitizenID, journey_id: str, patch: JourneyProgressPatch
    ) -> SavedJourney: ...


class InMemorySavedJourneyRepository:
    def __init__(self) -> None:
        self._records: dict[str, SavedJourney] = {}

    def create(self, journey: SavedJourney) -> SavedJourney:
        self._records[journey.journey_id] = journey
        return journey

    def get(self, owner_id: CitizenID, journey_id: str) -> SavedJourney | None:
        item = self._records.get(journey_id)
        return item if item is not None and item.owner_id == owner_id else None

    def list(self, owner_id: CitizenID) -> tuple[SavedJourney, ...]:
        return tuple(
            sorted(
                (item for item in self._records.values() if item.owner_id == owner_id),
                key=lambda item: item.created_at,
            )
        )

    def update(
        self, owner_id: CitizenID, journey_id: str, patch: JourneyProgressPatch
    ) -> SavedJourney:
        from datetime import UTC, datetime

        from app.core.exceptions import ResourceConflictError, ResourceNotFoundError
        from app.modules.journeys.saved_models import JourneyProgressStatus

        item = self.get(owner_id, journey_id)
        if item is None:
            raise ResourceNotFoundError()
        if item.version != patch.expected_version:
            raise ResourceConflictError()
        valid_steps = {step.step_number for step in item.preview.steps}
        valid_documents = {document.document_id for document in item.preview.required_documents}
        if (
            not set(patch.completed_step_numbers) <= valid_steps
            or not set(patch.checked_document_ids) <= valid_documents
        ):
            from app.core.exceptions import InvalidRequestError

            raise InvalidRequestError()
        complete = bool(valid_steps) and set(patch.completed_step_numbers) == valid_steps
        status = (
            JourneyProgressStatus.COMPLETED
            if complete
            else JourneyProgressStatus.IN_PROGRESS
            if patch.completed_step_numbers or patch.checked_document_ids
            else JourneyProgressStatus.NOT_STARTED
        )
        updated = item.model_copy(
            update={
                "completed_step_numbers": tuple(sorted(set(patch.completed_step_numbers))),
                "checked_document_ids": tuple(sorted(set(patch.checked_document_ids))),
                "status": status,
                "version": item.version + 1,
                "updated_at": datetime.now(UTC),
            }
        )
        self._records[journey_id] = updated
        return updated
