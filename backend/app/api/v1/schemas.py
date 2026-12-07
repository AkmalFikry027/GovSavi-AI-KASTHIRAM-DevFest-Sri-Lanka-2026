"""Public projections for authenticated Step 11 API operations."""

from typing import Literal

from app.core.security.safety_policy import SimulationMetadata
from app.modules.identity.models import IdentityAssurance
from app.shared.schemas.domain import (
    AssuranceStatus,
    DomainModel,
    UTCTimestamp,
    VerificationProvenance,
)


class IdentityAssuranceResponse(DomainModel):
    state: AssuranceStatus
    evidence_class: VerificationProvenance
    assurance_level: Literal[0, 2]
    currently_effective: bool
    provider_code: Literal["synthetic_demo"] | None = None
    issued_at: UTCTimestamp | None = None
    expires_at: UTCTimestamp | None = None
    revoked_at: UTCTimestamp | None = None
    simulation_metadata: SimulationMetadata | None = None

    @classmethod
    def from_assurance(
        cls, record: IdentityAssurance, *, at: UTCTimestamp
    ) -> "IdentityAssuranceResponse":
        effective = bool(
            record.state is AssuranceStatus.SIMULATED_VERIFIED
            and record.evidence_class is VerificationProvenance.SIMULATED
            and record.assurance_level == 2
            and record.expires_at is not None
            and record.expires_at > at
            and record.revoked_at is None
        )
        state = (
            AssuranceStatus.EXPIRED
            if record.state is AssuranceStatus.SIMULATED_VERIFIED and not effective
            else record.state
        )
        return cls(
            state=state,
            evidence_class=record.evidence_class,
            assurance_level=2 if effective else 0,
            currently_effective=effective,
            provider_code=record.provider_code,
            issued_at=record.issued_at,
            expires_at=record.expires_at,
            revoked_at=record.revoked_at,
            simulation_metadata=record.simulation_metadata,
        )
