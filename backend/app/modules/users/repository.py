"""Internal typed persistence contract, with no SDK objects in service interfaces."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from app.modules.identity.models import IdentityAssurance
from app.modules.users.models import (
    AccessibilityPreferences,
    CitizenAccount,
    CitizenProfile,
    FirebaseUIDBinding,
)
from app.modules.users.schemas import ProfileUpdateRequest
from app.shared.schemas.domain import CitizenID, FirebaseUID, SupportedLanguage


@dataclass(frozen=True)
class AccountRecords:
    binding: FirebaseUIDBinding
    account: CitizenAccount
    profile: CitizenProfile
    assurance: IdentityAssurance


class CitizenRepository(Protocol):
    def get_binding(self, uid: FirebaseUID) -> FirebaseUIDBinding | None: ...
    def get_account(self, citizen_id: CitizenID) -> CitizenAccount | None: ...
    def get_profile(self, citizen_id: CitizenID) -> CitizenProfile | None: ...
    def get_assurance(self, citizen_id: CitizenID) -> IdentityAssurance | None: ...
    def get_self(self, uid: FirebaseUID) -> AccountRecords | None: ...
    def initialize(
        self,
        uid: FirebaseUID,
        *,
        citizen_id: CitizenID,
        event_ids: tuple[CitizenID, CitizenID],
        language: SupportedLanguage,
        at: datetime,
        preferred_display_name: str | None = None,
        accessibility_preferences: AccessibilityPreferences | None = None,
    ) -> AccountRecords: ...
    def update_profile(
        self,
        uid: FirebaseUID,
        patch: ProfileUpdateRequest,
        *,
        at: datetime,
    ) -> AccountRecords: ...
    def request_deletion(
        self,
        uid: FirebaseUID,
        *,
        deletion_request_id: CitizenID,
        event_id: CitizenID,
        at: datetime,
        authorization_check: Callable[[AccountRecords, datetime], None],
    ) -> AccountRecords: ...
