"""Validated lifecycle event data, without persistence or actor authorization."""

from typing import Literal, Self
from uuid import UUID, uuid4

from pydantic import Field, model_validator

from app.shared.schemas.domain import (
    AccountStatus,
    CitizenID,
    DomainModel,
    PositiveVersion,
    ReasonCode,
    SchemaVersion,
    UTCTimestamp,
)


class AccountLifecycleEvent(DomainModel):
    event_id: CitizenID = Field(default_factory=uuid4)
    citizen_id: CitizenID
    event_type: Literal["account_lifecycle_changed"] = "account_lifecycle_changed"
    actor_ref: CitizenID
    occurred_at: UTCTimestamp
    from_state: AccountStatus | None
    to_state: AccountStatus
    reason_code: ReasonCode
    account_version: PositiveVersion
    request_id: UUID | None = None
    retention_until: UTCTimestamp | None = None
    schema_version: SchemaVersion = 1

    @model_validator(mode="after")
    def validate_transition(self) -> Self:
        transitions: dict[AccountStatus | None, set[AccountStatus]] = {
            None: {AccountStatus.INITIALIZING},
            AccountStatus.INITIALIZING: {AccountStatus.ACTIVE},
            AccountStatus.ACTIVE: {
                AccountStatus.SUSPENDED,
                AccountStatus.DISABLED,
                AccountStatus.DELETION_REQUESTED,
            },
            AccountStatus.SUSPENDED: {
                AccountStatus.ACTIVE,
                AccountStatus.DISABLED,
                AccountStatus.DELETION_REQUESTED,
            },
            AccountStatus.DISABLED: {AccountStatus.SUSPENDED, AccountStatus.DELETION_REQUESTED},
            AccountStatus.DELETION_REQUESTED: {AccountStatus.DELETED, AccountStatus.ANONYMIZED},
        }
        if self.to_state not in transitions.get(self.from_state, set()):
            raise ValueError("Unsupported lifecycle transition")
        if self.retention_until is not None and self.retention_until < self.occurred_at:
            raise ValueError("Retention end precedes event")
        return self
