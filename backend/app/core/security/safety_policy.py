"""Fail-closed operation policy for the GovSavi prototype."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import Annotated, Literal

from fastapi import Depends
from pydantic import BaseModel, ConfigDict

from app.core.config import Settings, get_settings


class Operation(StrEnum):
    """Supported application operation identifiers."""

    PUBLIC_SERVICE_DISCOVERY = "public_service_discovery"
    AI_ASSISTANCE = "ai_assistance"
    SYNTHETIC_KNOWLEDGE_RETRIEVAL = "synthetic_knowledge_retrieval"
    APPLICATION_PREPARATION = "application_preparation"
    SYNTHETIC_DOCUMENT_PROCESSING = "synthetic_document_processing"
    SIMULATED_IDENTITY_VERIFICATION = "simulated_identity_verification"
    SIMULATED_APPLICATION_SUBMISSION = "simulated_application_submission"
    REAL_IDENTITY_VERIFICATION = "real_identity_verification"
    REAL_GOVERNMENT_SUBMISSION = "real_government_submission"
    REAL_GOVERNMENT_PAYMENT = "real_government_payment"
    UNAUTHORIZED_CITIZEN_DATA_TRANSFER = "unauthorized_citizen_data_transfer"


class OperationClassification(StrEnum):
    """Distinguishes permitted prototype work from simulated and prohibited work."""

    PUBLIC = "public"
    PROTOTYPE = "prototype"
    SIMULATED = "simulated"
    REAL_WORLD = "real_world"
    UNAUTHORIZED_DATA_TRANSFER = "unauthorized_data_transfer"


class SafetyReasonCode(StrEnum):
    """Stable reason codes returned by policy decisions."""

    ALLOWED_PUBLIC_OPERATION = "allowed_public_operation"
    ALLOWED_PROTOTYPE_OPERATION = "allowed_prototype_operation"
    ALLOWED_SIMULATION = "allowed_simulation"
    DEMO_MODE_REQUIRED = "demo_mode_required"
    REAL_IDENTITY_VERIFICATION_PROHIBITED = "real_identity_verification_prohibited"
    REAL_GOVERNMENT_SUBMISSION_PROHIBITED = "real_government_submission_prohibited"
    REAL_GOVERNMENT_PAYMENT_PROHIBITED = "real_government_payment_prohibited"
    CITIZEN_DATA_TRANSFER_PROHIBITED = "citizen_data_transfer_prohibited"
    UNKNOWN_OPERATION = "unknown_operation"


@dataclass(frozen=True, slots=True)
class SafetyDecision:
    """Safe, structured result of evaluating one operation."""

    operation: Operation | None
    classification: OperationClassification | None
    permitted: bool
    reason_code: SafetyReasonCode
    explanation: str

    @property
    def is_simulated(self) -> bool:
        return self.classification is OperationClassification.SIMULATED


class OperationDeniedError(RuntimeError):
    """Raised when an operation is denied by the runtime safety policy."""

    def __init__(self, decision: SafetyDecision) -> None:
        if decision.permitted:
            raise ValueError("OperationDeniedError requires a denied safety decision")
        self.decision = decision
        super().__init__(decision.explanation)


class SimulationMetadata(BaseModel):
    """Fixed labels that prevent simulated results from implying official outcomes."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    is_simulated: Literal[True] = True
    result_label: Literal["SIMULATED - NOT AN OFFICIAL GOVERNMENT RESULT"] = (
        "SIMULATED - NOT AN OFFICIAL GOVERNMENT RESULT"
    )
    official_government_approval: Literal[False] = False
    real_submission_succeeded: Literal[False] = False
    citizen_identity_verified: Literal[False] = False


SIMULATION_METADATA = SimulationMetadata()

_OPERATION_CLASSIFICATIONS: Mapping[Operation, OperationClassification] = MappingProxyType(
    {
        Operation.PUBLIC_SERVICE_DISCOVERY: OperationClassification.PUBLIC,
        Operation.AI_ASSISTANCE: OperationClassification.PROTOTYPE,
        Operation.SYNTHETIC_KNOWLEDGE_RETRIEVAL: OperationClassification.SIMULATED,
        Operation.APPLICATION_PREPARATION: OperationClassification.PROTOTYPE,
        Operation.SYNTHETIC_DOCUMENT_PROCESSING: OperationClassification.SIMULATED,
        Operation.SIMULATED_IDENTITY_VERIFICATION: OperationClassification.SIMULATED,
        Operation.SIMULATED_APPLICATION_SUBMISSION: OperationClassification.SIMULATED,
        Operation.REAL_IDENTITY_VERIFICATION: OperationClassification.REAL_WORLD,
        Operation.REAL_GOVERNMENT_SUBMISSION: OperationClassification.REAL_WORLD,
        Operation.REAL_GOVERNMENT_PAYMENT: OperationClassification.REAL_WORLD,
        Operation.UNAUTHORIZED_CITIZEN_DATA_TRANSFER: (
            OperationClassification.UNAUTHORIZED_DATA_TRANSFER
        ),
    }
)

_PROHIBITED_OPERATIONS: Mapping[Operation, tuple[SafetyReasonCode, str]] = MappingProxyType(
    {
        Operation.REAL_IDENTITY_VERIFICATION: (
            SafetyReasonCode.REAL_IDENTITY_VERIFICATION_PROHIBITED,
            "Real identity verification is not authorized in this prototype.",
        ),
        Operation.REAL_GOVERNMENT_SUBMISSION: (
            SafetyReasonCode.REAL_GOVERNMENT_SUBMISSION_PROHIBITED,
            "Real government submissions are not authorized in this prototype.",
        ),
        Operation.REAL_GOVERNMENT_PAYMENT: (
            SafetyReasonCode.REAL_GOVERNMENT_PAYMENT_PROHIBITED,
            "Real government payments are not authorized in this prototype.",
        ),
        Operation.UNAUTHORIZED_CITIZEN_DATA_TRANSFER: (
            SafetyReasonCode.CITIZEN_DATA_TRANSFER_PROHIBITED,
            "Citizen data transfer is not authorized by the safety policy.",
        ),
    }
)


class SafetyPolicy:
    """Evaluate operations using validated settings without granting user access."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def evaluate(self, operation: Operation | str) -> SafetyDecision:
        """Return a fail-closed decision; unknown identifiers are never permitted."""
        try:
            resolved_operation = Operation(operation)
        except (TypeError, ValueError):
            return SafetyDecision(
                operation=None,
                classification=None,
                permitted=False,
                reason_code=SafetyReasonCode.UNKNOWN_OPERATION,
                explanation="This operation is not recognized or permitted.",
            )

        classification = _OPERATION_CLASSIFICATIONS.get(resolved_operation)
        if classification is None:
            return SafetyDecision(
                operation=None,
                classification=None,
                permitted=False,
                reason_code=SafetyReasonCode.UNKNOWN_OPERATION,
                explanation="This operation is not recognized or permitted.",
            )

        prohibited = _PROHIBITED_OPERATIONS.get(resolved_operation)
        if prohibited is not None:
            reason_code, explanation = prohibited
            return SafetyDecision(
                operation=resolved_operation,
                classification=classification,
                permitted=False,
                reason_code=reason_code,
                explanation=explanation,
            )

        if classification is OperationClassification.SIMULATED and not self._settings.demo_mode:
            return SafetyDecision(
                operation=resolved_operation,
                classification=classification,
                permitted=False,
                reason_code=SafetyReasonCode.DEMO_MODE_REQUIRED,
                explanation="Demo mode must be enabled for simulated operations.",
            )

        reason_code, explanation = {
            OperationClassification.PUBLIC: (
                SafetyReasonCode.ALLOWED_PUBLIC_OPERATION,
                "Public service discovery is permitted by the safety policy.",
            ),
            OperationClassification.PROTOTYPE: (
                SafetyReasonCode.ALLOWED_PROTOTYPE_OPERATION,
                "This prototype operation is permitted by the safety policy.",
            ),
            OperationClassification.SIMULATED: (
                SafetyReasonCode.ALLOWED_SIMULATION,
                "This simulated operation is permitted in demo mode.",
            ),
        }.get(
            classification,
            (
                SafetyReasonCode.UNKNOWN_OPERATION,
                "This operation is not recognized or permitted.",
            ),
        )
        permitted = reason_code is not SafetyReasonCode.UNKNOWN_OPERATION
        return SafetyDecision(
            operation=resolved_operation if permitted else None,
            classification=classification if permitted else None,
            permitted=permitted,
            reason_code=reason_code,
            explanation=explanation,
        )

    def enforce(self, operation: Operation | str) -> SafetyDecision:
        """Return an allowed decision or raise a typed denial exception."""
        decision = self.evaluate(operation)
        if not decision.permitted:
            raise OperationDeniedError(decision)
        return decision


def get_safety_policy(
    settings: Annotated[Settings, Depends(get_settings)],
) -> SafetyPolicy:
    """Provide the safety policy through FastAPI using validated application settings."""
    return SafetyPolicy(settings)
