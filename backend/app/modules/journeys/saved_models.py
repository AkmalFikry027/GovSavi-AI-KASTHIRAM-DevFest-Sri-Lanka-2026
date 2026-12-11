"""Citizen-owned saved journey state."""

from enum import StrEnum

from pydantic import Field

from app.modules.journeys.models import JourneyPreview
from app.shared.schemas.domain import CitizenID, DomainModel, UTCTimestamp


class JourneyProgressStatus(StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class SavedJourney(DomainModel):
    journey_id: str
    owner_id: CitizenID
    preview: JourneyPreview
    completed_step_numbers: tuple[int, ...] = ()
    checked_document_ids: tuple[str, ...] = ()
    status: JourneyProgressStatus = JourneyProgressStatus.NOT_STARTED
    version: int = Field(default=1, ge=1)
    created_at: UTCTimestamp
    updated_at: UTCTimestamp


class JourneyProgressPatch(DomainModel):
    expected_version: int = Field(ge=1)
    completed_step_numbers: tuple[int, ...]
    checked_document_ids: tuple[str, ...]
