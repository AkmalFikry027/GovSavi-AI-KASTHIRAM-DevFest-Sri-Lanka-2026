"""Self-service Firebase refresh-session revocation."""

from app.core.exceptions import ResourceNotFoundError
from app.core.security.authorization import AuthorizationContext, AuthorizationPolicy, Permission
from app.core.security.safety_policy import SafetyPolicy
from app.integrations.firebase.revocation import FirebaseSessionRevoker
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.auth.service import Clock, utc_now
from app.modules.users.repository import CitizenRepository


class SessionRevocationService:
    def __init__(
        self,
        repository: CitizenRepository,
        revoker: FirebaseSessionRevoker,
        safety_policy: SafetyPolicy,
        *,
        clock: Clock = utc_now,
    ) -> None:
        self._repository = repository
        self._revoker = revoker
        self._policy = AuthorizationPolicy(safety_policy, clock=clock)

    def revoke_all(self, principal: AuthenticatedPrincipal) -> None:
        records = self._repository.get_self(principal.firebase_uid)
        if records is None:
            raise ResourceNotFoundError()
        context = AuthorizationContext.from_account_records(principal, records)
        self._policy.require(context, Permission.SESSION_REVOKE_SELF)
        self._revoker.revoke_all(records.binding.firebase_uid)
