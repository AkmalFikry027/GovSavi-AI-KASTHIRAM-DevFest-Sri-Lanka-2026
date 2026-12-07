"""Principal-based simulated verification orchestration; no production routes."""

from datetime import datetime
from typing import Protocol
from uuid import uuid4

from pydantic import TypeAdapter

from app.core.exceptions import PermissionDeniedError, ResourceNotFoundError
from app.core.security.authorization import AuthorizationContext, AuthorizationPolicy, Permission
from app.core.security.safety_policy import SafetyPolicy
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.auth.service import Clock, utc_now
from app.modules.identity.models import IdentityAssurance
from app.modules.users.firestore_repository import require_active
from app.modules.users.repository import AccountRecords
from app.modules.verification.provider import (
    SyntheticOutcome,
    SyntheticVerificationProvider,
    VerificationProvider,
)
from app.modules.verification.repository import OperationResult, VerificationStore
from app.modules.verification.schemas import VerificationRequest, VerificationResponse
from app.shared.schemas.domain import (
    AssuranceStatus,
    FirebaseUID,
    UTCTimestamp,
    VerificationProvenance,
)


class AccountReader(Protocol):
    def get_self(self, uid: FirebaseUID) -> AccountRecords | None: ...


class SimulatedVerificationService:
    def __init__(
        self,
        repository: VerificationStore,
        account_reader: AccountReader,
        safety_policy: SafetyPolicy,
        *,
        provider: VerificationProvider | None = None,
        clock: Clock = utc_now,
    ) -> None:
        self._repository = repository
        self._account_reader = account_reader
        self._safety_policy = safety_policy
        self._provider = provider or SyntheticVerificationProvider()
        self._clock = clock

    def verify(
        self, principal: AuthenticatedPrincipal, request: VerificationRequest
    ) -> VerificationResponse:
        at = TypeAdapter(UTCTimestamp).validate_python(self._clock())
        records = self._account_reader.get_self(principal.firebase_uid)
        if records is None:
            raise ResourceNotFoundError()
        self._authorize(principal, records, at)
        outcome = self._provider.verify(request.scenario_id)
        attempt_id = uuid4()
        event_ids = (uuid4(), uuid4(), uuid4())
        final, historical, _replay = self._repository.persist(
            principal,
            operation_id=request.operation_id,
            scenario_id=request.scenario_id,
            outcome=outcome,
            attempt_id=attempt_id,
            event_ids=event_ids,
            at=at,
            authorization_check=lambda current, now: self._authorize(principal, current, now),
        )
        # A replay is historical. It reports current effectiveness from the current
        # authoritative record and never treats the stored outcome as current evidence.
        current_at = TypeAdapter(UTCTimestamp).validate_python(self._clock())
        return self._response(historical, final, current_at)

    def _authorize(
        self, principal: AuthenticatedPrincipal, records: AccountRecords, at: datetime
    ) -> None:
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
            raise PermissionDeniedError()
        require_active(records)
        context = AuthorizationContext.from_account_records(principal, records)
        policy = AuthorizationPolicy(self._safety_policy, clock=lambda: at)
        policy.require(context, Permission.IDENTITY_VERIFY_SIMULATED)

    @staticmethod
    def _response(
        result: OperationResult, assurance: IdentityAssurance, now: datetime
    ) -> VerificationResponse:
        effective = bool(
            result.outcome is SyntheticOutcome.ACCEPTED
            and assurance.state is AssuranceStatus.SIMULATED_VERIFIED
            and assurance.evidence_class is VerificationProvenance.SIMULATED
            and assurance.assurance_level == 2
            and assurance.current_attempt_id == result.attempt_id
            and assurance.expires_at is not None
            and assurance.expires_at > now
            and assurance.revoked_at is None
        )
        return VerificationResponse.historical(
            operation_id=result.operation_id,
            outcome=result.outcome.value,
            issued_at=result.issued_at,
            expires_at=result.expires_at,
            currently_effective=effective,
        )
