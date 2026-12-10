"""Shared validated values; these types confer no authentication or authorization."""

from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import (
    UUID4,
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
)

SIMULATION_VALIDITY = timedelta(hours=24)
REAUTHENTICATION_FRESHNESS = timedelta(minutes=5)
CitizenID = UUID4
PositiveVersion = Annotated[int, Field(strict=True, ge=1)]


def _schema_version(value: object) -> object:
    if type(value) is not int or value != 1:
        raise ValueError("Unsupported schema version")
    return value


SchemaVersion = Annotated[Literal[1], BeforeValidator(_schema_version)]


def _nonblank(value: str) -> str:
    if not value.strip():
        raise ValueError("Value must not be blank")
    return value


FirebaseUID = Annotated[
    str, StringConstraints(strict=True, min_length=1, max_length=128), AfterValidator(_nonblank)
]
DisplayName = Annotated[
    str, StringConstraints(strict=True, min_length=1, max_length=80), AfterValidator(_nonblank)
]
VersionLabel = Annotated[str, StringConstraints(strict=True, pattern=r"^[0-9]{1,4}$")]


def _timestamp_input(value: object) -> object:
    if not isinstance(value, (datetime, str)):
        raise ValueError("Use an aware datetime or ISO 8601 string")
    return value


UTCTimestamp = Annotated[
    AwareDatetime,
    BeforeValidator(_timestamp_input),
    AfterValidator(lambda value: value.astimezone(UTC)),
]


class SupportedLanguage(StrEnum):
    SINHALA = "si"
    TAMIL = "ta"
    ENGLISH = "en"


class AccountStatus(StrEnum):
    INITIALIZING = "initializing"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DISABLED = "disabled"
    DELETION_REQUESTED = "deletion_requested"
    DELETED = "deleted"
    ANONYMIZED = "anonymized"


class AccountRole(StrEnum):
    CITIZEN = "citizen"
    AUTHORIZED_REPRESENTATIVE = "authorized_representative"
    RESTRICTED_SUPPORT_OPERATOR = "restricted_support_operator"
    SYSTEM_ADMINISTRATOR = "system_administrator"


class AssuranceStatus(StrEnum):
    UNVERIFIED = "unverified"
    PENDING = "pending"
    SIMULATED_VERIFIED = "simulated_verified"
    REJECTED = "rejected"
    EXPIRED = "expired"
    REVOKED = "revoked"
    AUTHORITATIVELY_VERIFIED = "authoritatively_verified"


class VerificationProvenance(StrEnum):
    NONE = "none"
    SIMULATED = "simulated"
    AUTHORITATIVE = "authoritative"


class ReasonCode(StrEnum):
    INITIALIZATION = "initialization"
    SECURITY_REVIEW = "security_review"
    REVIEW_CLEARED = "review_cleared"
    OWNER_DELETION_REQUEST = "owner_deletion_request"
    CLEANUP_COMPLETED = "cleanup_completed"
    SYNTHETIC_ACCEPTED = "synthetic_accepted"
    SYNTHETIC_REJECTED = "synthetic_rejected"
    ASSURANCE_EXPIRED = "assurance_expired"
    EVIDENCE_REVOKED = "evidence_revoked"


def _firestore_value(value: Any) -> Any:
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, StrEnum):
        return value.value
    if isinstance(value, dict):
        return {k: _firestore_value(v) for k, v in value.items()}
    if isinstance(value, (set, frozenset)):
        return sorted(_firestore_value(v) for v in value)
    if isinstance(value, (list, tuple)):
        return [_firestore_value(v) for v in value]
    return value


class DomainModel(BaseModel):
    """Immutable validated records; revalidate untrusted data, never trust model_copy updates."""

    model_config = ConfigDict(
        extra="forbid", frozen=True, validate_default=True, hide_input_in_errors=True
    )

    def to_firestore(self) -> dict[str, Any]:
        """Return primitives with canonical UUID strings and native UTC datetimes."""
        return {k: _firestore_value(v) for k, v in self.model_dump(mode="python").items()}
