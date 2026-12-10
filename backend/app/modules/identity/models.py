"""Prototype assurance records, never authoritative identity or citizenship."""

from datetime import datetime
from typing import Literal, Self

from pydantic import TypeAdapter, model_validator

from app.core.security.safety_policy import SimulationMetadata
from app.shared.schemas.domain import (
    SIMULATION_VALIDITY,
    AssuranceStatus,
    CitizenID,
    DomainModel,
    PositiveVersion,
    ReasonCode,
    SchemaVersion,
    UTCTimestamp,
    VerificationProvenance,
    VersionLabel,
)


class IdentityAssurance(DomainModel):
    citizen_id: CitizenID
    state: AssuranceStatus = AssuranceStatus.UNVERIFIED
    evidence_class: VerificationProvenance = VerificationProvenance.NONE
    assurance_level: Literal[0, 2] = 0
    current_attempt_id: CitizenID | None = None
    provider_code: Literal["synthetic_demo"] | None = None
    provider_version: VersionLabel | None = None
    policy_version: VersionLabel = "1"
    issued_at: UTCTimestamp | None = None
    expires_at: UTCTimestamp | None = None
    revoked_at: UTCTimestamp | None = None
    reason_code: ReasonCode | None = None
    simulation_metadata: SimulationMetadata | None = None
    updated_at: UTCTimestamp
    version: PositiveVersion = 1
    schema_version: SchemaVersion = 1

    @model_validator(mode="after")
    def validate_assurance(self) -> Self:
        if self.state == AssuranceStatus.AUTHORITATIVELY_VERIFIED or (
            self.evidence_class == VerificationProvenance.AUTHORITATIVE
        ):
            raise ValueError("Authoritative verification is unavailable in the prototype")
        if self.state == AssuranceStatus.UNVERIFIED:
            if self.evidence_class != VerificationProvenance.NONE or any(
                value is not None
                for value in (
                    self.current_attempt_id,
                    self.provider_code,
                    self.provider_version,
                    self.issued_at,
                    self.expires_at,
                    self.revoked_at,
                    self.reason_code,
                    self.simulation_metadata,
                )
            ):
                raise ValueError("Unverified state cannot contain verification evidence")
        else:
            if self.evidence_class != VerificationProvenance.SIMULATED or any(
                value is None
                for value in (
                    self.current_attempt_id,
                    self.provider_code,
                    self.provider_version,
                    self.simulation_metadata,
                )
            ):
                raise ValueError("Prototype attempts require explicit simulated provenance")
        expected_level = 2 if self.state == AssuranceStatus.SIMULATED_VERIFIED else 0
        if type(self.assurance_level) is not int or self.assurance_level != expected_level:
            raise ValueError("Assurance level does not match state")
        if (self.issued_at is None) != (self.expires_at is None):
            raise ValueError("Issue and expiry timestamps must occur together")
        if self.state in {AssuranceStatus.SIMULATED_VERIFIED, AssuranceStatus.EXPIRED}:
            if self.issued_at is None:
                raise ValueError("Verified or expired evidence requires timestamps")
        if (
            self.state
            in {AssuranceStatus.UNVERIFIED, AssuranceStatus.PENDING, AssuranceStatus.REJECTED}
            and self.issued_at is not None
        ):
            raise ValueError("This state cannot have issued evidence")
        if self.issued_at is not None and self.expires_at is not None:
            if self.expires_at - self.issued_at != SIMULATION_VALIDITY:
                raise ValueError("Simulated evidence must be valid for 24 hours")
            if self.updated_at < self.issued_at:
                raise ValueError("Update precedes issue time")
            if self.state == AssuranceStatus.SIMULATED_VERIFIED and (
                self.updated_at >= self.expires_at
            ):
                raise ValueError("Expired evidence cannot be stored as current verification")
            if self.state == AssuranceStatus.EXPIRED and self.updated_at < self.expires_at:
                raise ValueError("Expiry event precedes evidence expiry")
        if (self.state == AssuranceStatus.REVOKED) != (self.revoked_at is not None):
            raise ValueError("Revocation timestamp does not match state")
        if self.revoked_at is not None:
            if self.revoked_at > self.updated_at or (
                self.issued_at is not None and self.revoked_at < self.issued_at
            ):
                raise ValueError("Invalid revocation timestamp")
        if (
            self.state
            in {AssuranceStatus.REJECTED, AssuranceStatus.REVOKED, AssuranceStatus.EXPIRED}
            and self.reason_code is None
        ):
            raise ValueError("Outcome requires a safe reason code")
        return self

    @classmethod
    def simulated(cls, *, citizen_id: CitizenID, attempt_id: CitizenID, at: datetime) -> Self:
        """Construct synthetic evidence only; caller must enforce demo/actor policy later."""
        issued = TypeAdapter(UTCTimestamp).validate_python(at)
        return cls(
            citizen_id=citizen_id,
            state=AssuranceStatus.SIMULATED_VERIFIED,
            evidence_class=VerificationProvenance.SIMULATED,
            assurance_level=2,
            current_attempt_id=attempt_id,
            provider_code="synthetic_demo",
            provider_version="1",
            issued_at=issued,
            expires_at=issued + SIMULATION_VALIDITY,
            updated_at=issued,
            reason_code=ReasonCode.SYNTHETIC_ACCEPTED,
            simulation_metadata=SimulationMetadata(),
        )
