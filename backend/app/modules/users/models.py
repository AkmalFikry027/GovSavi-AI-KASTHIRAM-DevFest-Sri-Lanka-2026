"""Server-owned account, provider binding and presentation preference records."""

from typing import Self
from uuid import uuid4

from pydantic import Field, StrictBool, model_validator

from app.shared.schemas.domain import (
    AccountRole,
    AccountStatus,
    CitizenID,
    DisplayName,
    DomainModel,
    FirebaseUID,
    PositiveVersion,
    SchemaVersion,
    SupportedLanguage,
    UTCTimestamp,
)


class CitizenAccount(DomainModel):
    citizen_id: CitizenID = Field(default_factory=uuid4)
    status: AccountStatus = AccountStatus.INITIALIZING
    permission_assignments: frozenset[AccountRole] = frozenset({AccountRole.CITIZEN})
    created_at: UTCTimestamp
    updated_at: UTCTimestamp
    version: PositiveVersion = 1
    schema_version: SchemaVersion = 1
    deletion_request_id: CitizenID | None = None
    deletion_requested_at: UTCTimestamp | None = None
    deletion_completed_at: UTCTimestamp | None = None

    @model_validator(mode="after")
    def validate_record(self) -> Self:
        if not self.permission_assignments:
            raise ValueError("At least one server-assigned role is required")
        if self.updated_at < self.created_at:
            raise ValueError("Update precedes creation")
        deletion = self.status in {
            AccountStatus.DELETION_REQUESTED,
            AccountStatus.DELETED,
            AccountStatus.ANONYMIZED,
        }
        if deletion != (self.deletion_request_id is not None):
            raise ValueError("Deletion receipt does not match account state")
        if deletion != (self.deletion_requested_at is not None):
            raise ValueError("Deletion request time does not match account state")
        terminal = self.status in {AccountStatus.DELETED, AccountStatus.ANONYMIZED}
        if terminal != (self.deletion_completed_at is not None):
            raise ValueError("Completion time does not match account state")
        if self.deletion_requested_at is not None:
            if not self.created_at <= self.deletion_requested_at <= self.updated_at:
                raise ValueError("Invalid deletion request time")
        if self.deletion_completed_at is not None:
            if self.deletion_requested_at is None or not (
                self.deletion_requested_at <= self.deletion_completed_at <= self.updated_at
            ):
                raise ValueError("Invalid deletion completion time")
        return self


class FirebaseUIDBinding(DomainModel):
    """Internal linkage, owned by users; uniqueness needs a future transaction."""

    firebase_uid: FirebaseUID = Field(repr=False)
    citizen_id: CitizenID
    created_at: UTCTimestamp
    schema_version: SchemaVersion = 1


class AccessibilityPreferences(DomainModel):
    larger_text: StrictBool = False
    high_contrast: StrictBool = False
    voice_guidance: StrictBool = False
    screen_reader_hints: StrictBool = False


class CitizenProfile(DomainModel):
    citizen_id: CitizenID
    preferred_display_name: DisplayName | None = Field(default=None, repr=False)
    preferred_language: SupportedLanguage
    accessibility_preferences: AccessibilityPreferences = Field(
        default_factory=AccessibilityPreferences
    )
    created_at: UTCTimestamp
    updated_at: UTCTimestamp
    version: PositiveVersion = 1
    schema_version: SchemaVersion = 1

    @model_validator(mode="after")
    def validate_times(self) -> Self:
        if self.updated_at < self.created_at:
            raise ValueError("Update precedes creation")
        return self
