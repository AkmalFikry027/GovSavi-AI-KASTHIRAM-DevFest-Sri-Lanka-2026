"""Strict public schemas for the synthetic identity demonstration."""

from datetime import datetime
from typing import Literal

from pydantic import UUID4, Field

from app.core.security.safety_policy import SimulationMetadata
from app.shared.schemas.domain import DomainModel, UTCTimestamp

ScenarioID = Literal["demo_success_v1", "demo_rejection_v1"]
VerificationResult = Literal["simulated_verified", "rejected"]


class VerificationRequest(DomainModel):
    operation_id: UUID4
    scenario_id: ScenarioID
    confirm_simulation: Literal[True]


class VerificationResponse(DomainModel):
    operation_id: UUID4
    outcome: VerificationResult
    is_simulated: Literal[True] = True
    currently_effective: bool
    issued_at: UTCTimestamp | None = None
    expires_at: UTCTimestamp | None = None
    simulation_metadata: SimulationMetadata = Field(default_factory=SimulationMetadata)

    @classmethod
    def historical(
        cls,
        *,
        operation_id: UUID4,
        outcome: VerificationResult,
        issued_at: datetime | None,
        expires_at: datetime | None,
        currently_effective: bool,
    ) -> "VerificationResponse":
        return cls(
            operation_id=operation_id,
            outcome=outcome,
            issued_at=issued_at,
            expires_at=expires_at,
            currently_effective=currently_effective,
        )
