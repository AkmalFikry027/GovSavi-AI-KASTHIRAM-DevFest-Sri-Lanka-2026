"""Strict citizen profile DTOs; no authentication bindings or security state."""

from typing import Literal, Self

from pydantic import Field, model_validator

from app.modules.users.models import AccessibilityPreferences, CitizenProfile
from app.shared.schemas.domain import (
    AccountStatus,
    CitizenID,
    DisplayName,
    DomainModel,
    PositiveVersion,
    SupportedLanguage,
    UTCTimestamp,
)


class AccountInitializeRequest(DomainModel):
    preferred_display_name: DisplayName | None = Field(default=None, repr=False)
    preferred_language: SupportedLanguage = SupportedLanguage.ENGLISH
    accessibility_preferences: AccessibilityPreferences = Field(
        default_factory=AccessibilityPreferences
    )


class DeletionRequest(DomainModel):
    confirm_deletion: Literal[True]


class DeletionRequestResponse(DomainModel):
    deletion_request_id: CitizenID
    account_status: AccountStatus
    requested_at: UTCTimestamp


class ProfileResponse(DomainModel):
    preferred_display_name: DisplayName | None = Field(default=None, repr=False)
    preferred_language: SupportedLanguage
    accessibility_preferences: AccessibilityPreferences
    created_at: UTCTimestamp
    updated_at: UTCTimestamp
    version: PositiveVersion

    @classmethod
    def from_profile(cls, profile: CitizenProfile) -> Self:
        return cls.model_validate(profile.model_dump(include=set(cls.model_fields)))

    @model_validator(mode="after")
    def validate_times(self) -> Self:
        if self.updated_at < self.created_at:
            raise ValueError("Update precedes creation")
        return self


class AccountResponse(DomainModel):
    citizen_id: CitizenID
    account_status: AccountStatus
    profile: ProfileResponse | None = None
    deletion_request_id: CitizenID | None = None
    deletion_requested_at: UTCTimestamp | None = None


class ProfileUpdateRequest(DomainModel):
    """Omitted fields stay unchanged; name=null clears the optional display name."""

    expected_version: PositiveVersion
    preferred_display_name: DisplayName | None = Field(default=None, repr=False)
    preferred_language: SupportedLanguage | None = None
    accessibility_preferences: AccessibilityPreferences | None = None

    @model_validator(mode="after")
    def validate_patch(self) -> Self:
        changed = self.model_fields_set - {"expected_version"}
        if not changed:
            raise ValueError("At least one preference must be supplied")
        for field in ("preferred_language", "accessibility_preferences"):
            if field in changed and getattr(self, field) is None:
                raise ValueError("Only display name may be cleared")
        if self.accessibility_preferences is not None:
            if not self.accessibility_preferences.model_fields_set:
                raise ValueError("Accessibility update must specify a preference")
        return self
