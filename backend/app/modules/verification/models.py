"""Synthetic verification event data; no verification provider or workflow."""

from enum import StrEnum
from typing import Literal, Self
from uuid import UUID, uuid4

from pydantic import Field, model_validator

from app.shared.schemas.domain import (
    AssuranceStatus,
    CitizenID,
    DomainModel,
    ReasonCode,
    SchemaVersion,
    UTCTimestamp,
    VerificationProvenance,
    VersionLabel,
)


class VerificationEventType(StrEnum):
    STARTED = "started"
    SIMULATED_ACCEPTED = "simulated_accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"
    REVOKED = "revoked"


class VerificationEvent(DomainModel):
    event_id: CitizenID = Field(default_factory=uuid4)
    citizen_id: CitizenID
    attempt_id: CitizenID
    event_type: VerificationEventType
    actor_ref: CitizenID
    occurred_at: UTCTimestamp
    from_state: AssuranceStatus
    to_state: AssuranceStatus
    provider_code: Literal["synthetic_demo"] = "synthetic_demo"
    policy_version: VersionLabel = "1"
    evidence_class: Literal[VerificationProvenance.SIMULATED] = VerificationProvenance.SIMULATED
    reason_code: ReasonCode | None = None
    request_id: UUID | None = None
    retention_until: UTCTimestamp | None = None
    schema_version: SchemaVersion = 1

    @model_validator(mode="after")
    def validate_transition(self) -> Self:
        transitions = {
            AssuranceStatus.UNVERIFIED: {AssuranceStatus.PENDING},
            AssuranceStatus.PENDING: {
                AssuranceStatus.SIMULATED_VERIFIED,
                AssuranceStatus.REJECTED,
                AssuranceStatus.REVOKED,
            },
            AssuranceStatus.SIMULATED_VERIFIED: {AssuranceStatus.EXPIRED, AssuranceStatus.REVOKED},
            AssuranceStatus.REJECTED: {AssuranceStatus.PENDING},
            AssuranceStatus.EXPIRED: {AssuranceStatus.PENDING},
            AssuranceStatus.REVOKED: {AssuranceStatus.PENDING},
        }
        target = {
            VerificationEventType.STARTED: AssuranceStatus.PENDING,
            VerificationEventType.SIMULATED_ACCEPTED: AssuranceStatus.SIMULATED_VERIFIED,
            VerificationEventType.REJECTED: AssuranceStatus.REJECTED,
            VerificationEventType.EXPIRED: AssuranceStatus.EXPIRED,
            VerificationEventType.REVOKED: AssuranceStatus.REVOKED,
        }
        if self.to_state not in transitions.get(self.from_state, set()) or (
            target[self.event_type] != self.to_state
        ):
            raise ValueError("Unsupported verification event transition")
        if self.event_type != VerificationEventType.STARTED and self.reason_code is None:
            raise ValueError("Verification outcome requires a safe reason code")
        if self.retention_until is not None and self.retention_until < self.occurred_at:
            raise ValueError("Retention end precedes event")
        return self
