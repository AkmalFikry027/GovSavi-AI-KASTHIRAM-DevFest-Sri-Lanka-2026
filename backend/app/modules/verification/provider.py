"""Deterministic, local-only synthetic verification outcome provider."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from app.modules.verification.schemas import ScenarioID


class SyntheticOutcome(StrEnum):
    ACCEPTED = "simulated_verified"
    REJECTED = "rejected"


@dataclass(frozen=True, slots=True)
class SyntheticScenario:
    scenario_id: ScenarioID
    outcome: SyntheticOutcome


class VerificationProvider(Protocol):
    def verify(self, scenario_id: str) -> SyntheticOutcome: ...


_SCENARIOS = {
    "demo_success_v1": SyntheticOutcome.ACCEPTED,
    "demo_rejection_v1": SyntheticOutcome.REJECTED,
}


class SyntheticVerificationProvider:
    """Return a fixed demonstration outcome; never contacts a provider or handles evidence."""

    def verify(self, scenario_id: str) -> SyntheticOutcome:
        try:
            return _SCENARIOS[scenario_id]
        except (KeyError, TypeError):
            raise ValueError("Unsupported synthetic scenario") from None
