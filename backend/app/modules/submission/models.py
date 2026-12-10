"""Explicitly simulated application receipts and tracking events."""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from app.shared.schemas.domain import DomainModel, PositiveVersion, SupportedLanguage, UTCTimestamp


class SimulatedSubmissionStatus(StrEnum):
    RECEIVED = "demo_received"
    IN_PROGRESS = "demo_in_progress"
    CANCELLED = "demo_cancelled"


class SubmissionActivityType(StrEnum):
    RECEIVED = "demo_received"
    STATUS_UPDATED = "demo_status_updated"
    CANCELLED = "demo_cancelled"


class SubmissionActivity(DomainModel):
    event_id: str
    event_type: SubmissionActivityType
    occurred_at: UTCTimestamp


class SimulatedReceipt(DomainModel):
    receipt_id: str
    draft_id: str
    owner_id: str = Field(repr=False)
    service_id: str
    template_id: str
    template_version: PositiveVersion
    language: SupportedLanguage
    submitted_draft_version: PositiveVersion
    status: SimulatedSubmissionStatus = SimulatedSubmissionStatus.RECEIVED
    is_simulated: Literal[True] = True
    label: Literal["DEMONSTRATION RECEIPT — NOT AN OFFICIAL SUBMISSION"] = (
        "DEMONSTRATION RECEIPT — NOT AN OFFICIAL SUBMISSION"
    )
    real_submission_succeeded: Literal[False] = False
    idempotency_key_hash: Annotated[
        str, StringConstraints(strict=True, min_length=64, max_length=64, pattern=r"^[a-f0-9]{64}$")
    ] = Field(repr=False)
    activity: tuple[SubmissionActivity, ...] = Field(max_length=50)
    created_at: UTCTimestamp
    updated_at: UTCTimestamp


class SimulatedSubmissionRequest(DomainModel):
    expected_version: PositiveVersion
    idempotency_key: Annotated[
        str,
        StringConstraints(
            strict=True,
            min_length=16,
            max_length=128,
            pattern=r"^[A-Za-z0-9._~-]+$",
        ),
    ] = Field(repr=False)


class SubmissionCancellationRequest(DomainModel):
    expected_version: PositiveVersion


class SimulatedSubmissionResponse(DomainModel):
    receipt: SimulatedReceipt
    disclaimer: str
