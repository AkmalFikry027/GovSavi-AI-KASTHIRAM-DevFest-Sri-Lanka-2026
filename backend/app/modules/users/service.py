"""Explicit self-service operations; no client IDs, delegation or privileged management."""

from uuid import uuid4

from pydantic import TypeAdapter

from app.core.exceptions import (
    PermissionDeniedError,
    ResourceNotFoundError,
    ServiceUnavailableError,
)
from app.core.security.authorization import AuthorizationContext, AuthorizationPolicy, Permission
from app.core.security.safety_policy import SafetyPolicy
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.auth.service import Clock, utc_now
from app.modules.users.firestore_repository import require_active
from app.modules.users.models import AccessibilityPreferences
from app.modules.users.repository import AccountRecords, CitizenRepository
from app.modules.users.schemas import (
    AccountResponse,
    DeletionRequestResponse,
    ProfileResponse,
    ProfileUpdateRequest,
)
from app.shared.schemas.domain import AccountStatus, SupportedLanguage, UTCTimestamp


class CitizenAccountService:
    def __init__(self, repository: CitizenRepository, *, clock: Clock = utc_now) -> None:
        self._repository = repository
        self._clock = clock

    @staticmethod
    def _owned(principal: AuthenticatedPrincipal, records: AccountRecords) -> None:
        if (
            records.binding.firebase_uid != principal.firebase_uid
            or len(
                {
                    records.binding.citizen_id,
                    records.account.citizen_id,
                    records.profile.citizen_id,
                    records.assurance.citizen_id,
                }
            )
            != 1
        ):
            raise ServiceUnavailableError()
        require_active(records)

    def initialize(
        self,
        principal: AuthenticatedPrincipal,
        *,
        language: SupportedLanguage,
        preferred_display_name: str | None = None,
        accessibility_preferences: AccessibilityPreferences | None = None,
    ) -> ProfileResponse:
        records = self._repository.initialize(
            principal.firebase_uid,
            citizen_id=uuid4(),
            event_ids=(uuid4(), uuid4()),
            language=language,
            at=TypeAdapter(UTCTimestamp).validate_python(self._clock()),
            preferred_display_name=preferred_display_name,
            accessibility_preferences=accessibility_preferences,
        )
        self._owned(principal, records)
        return ProfileResponse.from_profile(records.profile)

    def get_account_summary(self, principal: AuthenticatedPrincipal) -> AccountResponse:
        records = self._repository.get_self(principal.firebase_uid)
        if records is None:
            raise ResourceNotFoundError()
        self._consistent_owner(principal, records)
        if records.account.status not in {
            AccountStatus.ACTIVE,
            AccountStatus.SUSPENDED,
            AccountStatus.DELETION_REQUESTED,
        }:
            raise PermissionDeniedError()
        return AccountResponse(
            citizen_id=records.account.citizen_id,
            account_status=records.account.status,
            profile=(
                ProfileResponse.from_profile(records.profile)
                if records.account.status is AccountStatus.ACTIVE
                else None
            ),
            deletion_request_id=records.account.deletion_request_id,
            deletion_requested_at=records.account.deletion_requested_at,
        )

    @staticmethod
    def _consistent_owner(principal: AuthenticatedPrincipal, records: AccountRecords) -> None:
        if (
            records.binding.firebase_uid != principal.firebase_uid
            or len(
                {
                    records.binding.citizen_id,
                    records.account.citizen_id,
                    records.profile.citizen_id,
                    records.assurance.citizen_id,
                }
            )
            != 1
        ):
            raise ServiceUnavailableError()

    def request_deletion(
        self, principal: AuthenticatedPrincipal, *, safety_policy: SafetyPolicy
    ) -> DeletionRequestResponse:
        at = TypeAdapter(UTCTimestamp).validate_python(self._clock())

        def authorize(records: AccountRecords, now) -> None:
            self._consistent_owner(principal, records)
            policy = AuthorizationPolicy(safety_policy, clock=lambda: now)
            policy.require(
                AuthorizationContext.from_account_records(principal, records),
                Permission.ACCOUNT_DELETE_REQUEST_SELF,
            )

        records = self._repository.request_deletion(
            principal.firebase_uid,
            deletion_request_id=uuid4(),
            event_id=uuid4(),
            at=at,
            authorization_check=authorize,
        )
        deletion_request_id = records.account.deletion_request_id
        requested_at = records.account.deletion_requested_at
        if deletion_request_id is None or requested_at is None:
            raise ServiceUnavailableError()
        return DeletionRequestResponse(
            deletion_request_id=deletion_request_id,
            account_status=records.account.status,
            requested_at=requested_at,
        )

    def get_profile(self, principal: AuthenticatedPrincipal) -> ProfileResponse:
        records = self._repository.get_self(principal.firebase_uid)
        if records is None:
            raise ResourceNotFoundError()
        self._owned(principal, records)
        return ProfileResponse.from_profile(records.profile)

    def update_profile(
        self, principal: AuthenticatedPrincipal, patch: ProfileUpdateRequest
    ) -> ProfileResponse:
        records = self._repository.update_profile(
            principal.firebase_uid,
            patch,
            at=TypeAdapter(UTCTimestamp).validate_python(self._clock()),
        )
        self._owned(principal, records)
        return ProfileResponse.from_profile(records.profile)
