"""Deny-by-default RBAC/ABAC policy for future protected application operations."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Final

from pydantic import TypeAdapter

from app.core.exceptions import AuthenticationRequiredError, PermissionDeniedError
from app.core.security.safety_policy import (
    Operation,
    SafetyPolicy,
)
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.auth.service import require_recent_authentication, utc_now
from app.modules.identity.models import IdentityAssurance
from app.modules.users.repository import AccountRecords
from app.shared.schemas.domain import (
    AccountRole,
    AccountStatus,
    AssuranceStatus,
    CitizenID,
    UTCTimestamp,
    VerificationProvenance,
)

Clock = Callable[[], datetime]


class AuthorizationActorType(StrEnum):
    GUEST = "guest"
    AUTHENTICATED = "authenticated"
    CITIZEN = "citizen"


class Permission(StrEnum):
    """Known policy operations. Values do not grant permissions by themselves."""

    PUBLIC_SERVICE_DISCOVERY = "public.service_discovery"
    AI_ASSISTANCE = "ai.general_assistance"
    ACCOUNT_INITIALIZE = "account.initialize_self"
    ACCOUNT_READ_SELF = "account.read_self"
    PROFILE_READ_SELF = "profile.read_self"
    PROFILE_UPDATE_SELF = "profile.update_self"
    APPLICATION_PREPARE_SELF = "application.prepare_self"
    APPLICATION_PERSIST_SELF = "application.persist_self"
    APPLICATION_REVIEW_CONFIRM_SELF = "application.review_confirm_self"
    IDENTITY_VERIFY_SIMULATED = "identity.verify_simulated_self"
    IDENTITY_ASSURANCE_READ_SELF = "identity.assurance.read_self"
    APPLICATION_SUBMIT_SIMULATED = "application.submit_simulated_self"
    ACCOUNT_DELETE_REQUEST_SELF = "account.request_deletion_self"
    SESSION_REVOKE_SELF = "session.revoke_self"
    IDENTITY_VERIFY_REAL = "identity.verify_real"
    APPLICATION_SUBMIT_REAL = "application.submit_real"
    PAYMENT_REAL = "payment.real"
    CITIZEN_DATA_TRANSFER = "citizen_data.transfer_unauthorized"
    REPRESENTATIVE_ACCESS = "representative.access"
    SUPPORT_ACCESS = "support.access"
    ADMINISTRATOR_ACCESS = "administrator.access"
    GOVERNMENT_OFFICER_ACCESS = "government_officer.access"


class DecisionCode(StrEnum):
    ALLOWED = "allowed"
    UNKNOWN_OPERATION = "unknown_operation"
    AUTHENTICATION_REQUIRED = "authentication_required"
    ACCOUNT_REQUIRED = "account_required"
    ACCOUNT_INACTIVE = "account_inactive"
    ROLE_NOT_AUTHORIZED = "role_not_authorized"
    OWNERSHIP_REQUIRED = "ownership_required"
    OWNERSHIP_MISMATCH = "ownership_mismatch"
    ASSURANCE_REQUIRED = "assurance_required"
    ASSURANCE_INVALID = "assurance_invalid"
    RECENT_AUTHENTICATION_REQUIRED = "recent_authentication_required"
    SAFETY_POLICY_DENIED = "safety_policy_denied"


@dataclass(frozen=True, slots=True)
class AuthorizationContext:
    """Trusted server-built actor state; never parse this type from a request body."""

    actor_type: AuthorizationActorType
    principal: AuthenticatedPrincipal | None = field(default=None, repr=False)
    citizen_id: CitizenID | None = field(default=None, repr=False)
    roles: frozenset[AccountRole] = field(default=frozenset(), repr=False)
    account_status: AccountStatus | None = field(default=None, repr=False)
    assurance: IdentityAssurance | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.actor_type is AuthorizationActorType.GUEST:
            if (
                any(
                    value is not None
                    for value in (
                        self.principal,
                        self.citizen_id,
                        self.account_status,
                        self.assurance,
                    )
                )
                or self.roles
            ):
                raise ValueError("Guest context cannot contain authenticated account state")
            return
        if self.principal is None:
            raise ValueError("Authenticated context requires a verified principal")
        has_account = any(
            value is not None for value in (self.citizen_id, self.account_status, self.assurance)
        ) or bool(self.roles)
        if self.actor_type is AuthorizationActorType.AUTHENTICATED and has_account:
            raise ValueError("Uninitialized context cannot contain account state")
        if self.actor_type is AuthorizationActorType.CITIZEN:
            if (
                self.citizen_id is None
                or self.account_status is None
                or self.assurance is None
                or not self.roles
                or self.assurance.citizen_id != self.citizen_id
            ):
                raise ValueError("Citizen context requires consistent server account records")

    @classmethod
    def guest(cls) -> "AuthorizationContext":
        return cls(actor_type=AuthorizationActorType.GUEST)

    @classmethod
    def authenticated(cls, principal: AuthenticatedPrincipal) -> "AuthorizationContext":
        return cls(actor_type=AuthorizationActorType.AUTHENTICATED, principal=principal)

    @classmethod
    def from_account_records(
        cls, principal: AuthenticatedPrincipal, records: AccountRecords
    ) -> "AuthorizationContext":
        identifiers = {
            records.binding.citizen_id,
            records.account.citizen_id,
            records.profile.citizen_id,
            records.assurance.citizen_id,
        }
        if records.binding.firebase_uid != principal.firebase_uid or len(identifiers) != 1:
            raise PermissionDeniedError()
        return cls(
            actor_type=AuthorizationActorType.CITIZEN,
            principal=principal,
            citizen_id=records.account.citizen_id,
            roles=records.account.permission_assignments,
            account_status=records.account.status,
            assurance=records.assurance,
        )


@dataclass(frozen=True, slots=True)
class AuthorizationDecision:
    permission: Permission | None
    allowed: bool
    code: DecisionCode
    explanation: str


@dataclass(frozen=True, slots=True)
class _Rule:
    safety_operation: Operation | None = None
    guest_allowed: bool = False
    authenticated_required: bool = True
    account_required: bool = True
    allowed_statuses: frozenset[AccountStatus] = frozenset({AccountStatus.ACTIVE})
    recent_authentication: bool = False
    assurance_required: bool = False
    ownership_required: bool = False
    explicit_deny: bool = False


_CITIZEN = frozenset({AccountRole.CITIZEN})
_ROLE_PERMISSIONS: Final[Mapping[AccountRole, frozenset[Permission]]] = {
    AccountRole.CITIZEN: frozenset(
        {
            Permission.ACCOUNT_INITIALIZE,
            Permission.ACCOUNT_READ_SELF,
            Permission.PROFILE_READ_SELF,
            Permission.PROFILE_UPDATE_SELF,
            Permission.APPLICATION_PREPARE_SELF,
            Permission.APPLICATION_PERSIST_SELF,
            Permission.APPLICATION_REVIEW_CONFIRM_SELF,
            Permission.IDENTITY_VERIFY_SIMULATED,
            Permission.IDENTITY_ASSURANCE_READ_SELF,
            Permission.APPLICATION_SUBMIT_SIMULATED,
            Permission.ACCOUNT_DELETE_REQUEST_SELF,
            Permission.SESSION_REVOKE_SELF,
        }
    )
}
_RULES: Final[Mapping[Permission, _Rule]] = {
    Permission.PUBLIC_SERVICE_DISCOVERY: _Rule(
        safety_operation=Operation.PUBLIC_SERVICE_DISCOVERY,
        guest_allowed=True,
        authenticated_required=False,
        account_required=False,
    ),
    Permission.AI_ASSISTANCE: _Rule(
        safety_operation=Operation.AI_ASSISTANCE,
        guest_allowed=True,
        authenticated_required=False,
        account_required=False,
    ),
    Permission.ACCOUNT_INITIALIZE: _Rule(
        authenticated_required=True,
        account_required=False,
    ),
    Permission.ACCOUNT_READ_SELF: _Rule(
        allowed_statuses=frozenset(
            {
                AccountStatus.ACTIVE,
                AccountStatus.SUSPENDED,
                AccountStatus.DELETION_REQUESTED,
            }
        ),
    ),
    Permission.PROFILE_READ_SELF: _Rule(),
    Permission.PROFILE_UPDATE_SELF: _Rule(),
    Permission.APPLICATION_PREPARE_SELF: _Rule(
        safety_operation=Operation.APPLICATION_PREPARATION,
    ),
    Permission.APPLICATION_PERSIST_SELF: _Rule(
        safety_operation=Operation.APPLICATION_PREPARATION,
        ownership_required=True,
    ),
    Permission.APPLICATION_REVIEW_CONFIRM_SELF: _Rule(
        safety_operation=Operation.APPLICATION_PREPARATION,
        recent_authentication=True,
        assurance_required=True,
        ownership_required=True,
    ),
    Permission.IDENTITY_VERIFY_SIMULATED: _Rule(
        safety_operation=Operation.SIMULATED_IDENTITY_VERIFICATION,
        recent_authentication=True,
    ),
    Permission.IDENTITY_ASSURANCE_READ_SELF: _Rule(),
    Permission.APPLICATION_SUBMIT_SIMULATED: _Rule(
        safety_operation=Operation.SIMULATED_APPLICATION_SUBMISSION,
        recent_authentication=True,
        assurance_required=True,
        ownership_required=True,
    ),
    Permission.ACCOUNT_DELETE_REQUEST_SELF: _Rule(
        allowed_statuses=frozenset(
            {
                AccountStatus.ACTIVE,
                AccountStatus.SUSPENDED,
                AccountStatus.DELETION_REQUESTED,
            }
        ),
        recent_authentication=True,
    ),
    Permission.SESSION_REVOKE_SELF: _Rule(recent_authentication=True),
    Permission.IDENTITY_VERIFY_REAL: _Rule(
        safety_operation=Operation.REAL_IDENTITY_VERIFICATION,
        explicit_deny=True,
    ),
    Permission.APPLICATION_SUBMIT_REAL: _Rule(
        safety_operation=Operation.REAL_GOVERNMENT_SUBMISSION,
        explicit_deny=True,
    ),
    Permission.PAYMENT_REAL: _Rule(
        safety_operation=Operation.REAL_GOVERNMENT_PAYMENT,
        explicit_deny=True,
    ),
    Permission.CITIZEN_DATA_TRANSFER: _Rule(
        safety_operation=Operation.UNAUTHORIZED_CITIZEN_DATA_TRANSFER,
        explicit_deny=True,
    ),
    Permission.REPRESENTATIVE_ACCESS: _Rule(explicit_deny=True),
    Permission.SUPPORT_ACCESS: _Rule(explicit_deny=True),
    Permission.ADMINISTRATOR_ACCESS: _Rule(explicit_deny=True),
    Permission.GOVERNMENT_OFFICER_ACCESS: _Rule(explicit_deny=True),
}


class AuthorizationPolicy:
    """Evaluate every authorization layer; no role or allow result bypasses safety."""

    def __init__(
        self,
        safety_policy: SafetyPolicy,
        *,
        clock: Clock = utc_now,
    ) -> None:
        self._safety_policy = safety_policy
        self._clock = clock

    def evaluate(
        self,
        context: AuthorizationContext,
        permission: Permission | str,
        *,
        resource_owner_id: CitizenID | None = None,
    ) -> AuthorizationDecision:
        try:
            resolved = Permission(permission)
        except (TypeError, ValueError):
            return _denied(None, DecisionCode.UNKNOWN_OPERATION)
        rule = _RULES.get(resolved)
        if rule is None:
            return _denied(resolved, DecisionCode.UNKNOWN_OPERATION)

        if rule.safety_operation is not None:
            safety = self._safety_policy.evaluate(rule.safety_operation)
            safety_denied = not safety.permitted
        else:
            safety_denied = False
        if rule.explicit_deny:
            if safety_denied:
                return _denied(resolved, DecisionCode.SAFETY_POLICY_DENIED)
            return _denied(resolved, DecisionCode.ROLE_NOT_AUTHORIZED)
        if context.actor_type is AuthorizationActorType.GUEST:
            if rule.guest_allowed:
                return _allowed(resolved)
            return _denied(resolved, DecisionCode.AUTHENTICATION_REQUIRED)
        if rule.authenticated_required and context.principal is None:
            return _denied(resolved, DecisionCode.AUTHENTICATION_REQUIRED)

        if resolved is Permission.ACCOUNT_INITIALIZE:
            if context.actor_type is AuthorizationActorType.AUTHENTICATED:
                return _allowed(resolved)
            if context.actor_type is AuthorizationActorType.CITIZEN:
                if context.account_status is not AccountStatus.ACTIVE:
                    return _denied(resolved, DecisionCode.ACCOUNT_INACTIVE)
                return self._check_supported_roles(context, resolved)

        if rule.account_required and context.actor_type is not AuthorizationActorType.CITIZEN:
            return _denied(resolved, DecisionCode.ACCOUNT_REQUIRED)
        if rule.account_required:
            if context.account_status not in rule.allowed_statuses:
                return _denied(resolved, DecisionCode.ACCOUNT_INACTIVE)
            role_decision = self._check_supported_roles(context, resolved)
            if not role_decision.allowed:
                return role_decision

        if rule.ownership_required:
            ownership = self.evaluate_ownership(context, resource_owner_id)
            if not ownership.allowed:
                return AuthorizationDecision(
                    permission=resolved,
                    allowed=False,
                    code=ownership.code,
                    explanation=ownership.explanation,
                )

        if rule.assurance_required:
            if context.assurance is None or context.assurance.state in {
                AssuranceStatus.UNVERIFIED,
                AssuranceStatus.PENDING,
                AssuranceStatus.REJECTED,
            }:
                return _denied(resolved, DecisionCode.ASSURANCE_REQUIRED)
            if not self._has_valid_simulated_assurance(context):
                return _denied(resolved, DecisionCode.ASSURANCE_INVALID)

        if rule.recent_authentication:
            if context.principal is None:
                return _denied(resolved, DecisionCode.AUTHENTICATION_REQUIRED)
            try:
                require_recent_authentication(context.principal, clock=self._clock)
            except AuthenticationRequiredError:
                return _denied(resolved, DecisionCode.RECENT_AUTHENTICATION_REQUIRED)

        if safety_denied:
            return _denied(resolved, DecisionCode.SAFETY_POLICY_DENIED)

        return _allowed(resolved)

    def evaluate_ownership(
        self,
        context: AuthorizationContext,
        resource_owner_id: CitizenID | None,
    ) -> AuthorizationDecision:
        if context.actor_type is not AuthorizationActorType.CITIZEN or context.citizen_id is None:
            return _denied(None, DecisionCode.ACCOUNT_REQUIRED)
        if context.account_status is not AccountStatus.ACTIVE:
            return _denied(None, DecisionCode.ACCOUNT_INACTIVE)
        if context.roles != _CITIZEN:
            return _denied(None, DecisionCode.ROLE_NOT_AUTHORIZED)
        if resource_owner_id is None:
            return _denied(None, DecisionCode.OWNERSHIP_REQUIRED)
        try:
            owner = TypeAdapter(CitizenID).validate_python(resource_owner_id)
        except (TypeError, ValueError):
            return _denied(None, DecisionCode.OWNERSHIP_REQUIRED)
        if owner != context.citizen_id:
            return _denied(None, DecisionCode.OWNERSHIP_MISMATCH)
        return _allowed(None)

    def require_resource_ownership(
        self,
        context: AuthorizationContext,
        resource_owner_id: CitizenID | None,
    ) -> AuthorizationContext:
        """Validate a server-loaded owner; always combine with operation permission."""
        if not self.evaluate_ownership(context, resource_owner_id).allowed:
            raise PermissionDeniedError()
        return context

    def require_simulated_assurance(self, context: AuthorizationContext) -> AuthorizationContext:
        """Require current, unrevoked Level 2 synthetic assurance."""
        if not self._has_valid_simulated_assurance(context):
            raise PermissionDeniedError()
        return context

    def require(
        self,
        context: AuthorizationContext,
        permission: Permission | str,
        *,
        resource_owner_id: CitizenID | None = None,
    ) -> AuthorizationContext:
        decision = self.evaluate(context, permission, resource_owner_id=resource_owner_id)
        if decision.allowed:
            return context
        if decision.code in {
            DecisionCode.AUTHENTICATION_REQUIRED,
            DecisionCode.RECENT_AUTHENTICATION_REQUIRED,
        }:
            raise AuthenticationRequiredError()
        if decision.code is DecisionCode.SAFETY_POLICY_DENIED:
            operation = _RULES[Permission(permission)].safety_operation
            if operation is not None:
                self._safety_policy.enforce(operation)
        raise PermissionDeniedError()

    def _check_supported_roles(
        self, context: AuthorizationContext, permission: Permission
    ) -> AuthorizationDecision:
        # No representative, support, administrator or officer role has a grant.
        if context.roles != _CITIZEN or permission not in _ROLE_PERMISSIONS[AccountRole.CITIZEN]:
            return _denied(permission, DecisionCode.ROLE_NOT_AUTHORIZED)
        return _allowed(permission)

    def _has_valid_simulated_assurance(self, context: AuthorizationContext) -> bool:
        assurance = context.assurance
        now = TypeAdapter(UTCTimestamp).validate_python(self._clock())
        return bool(
            context.actor_type is AuthorizationActorType.CITIZEN
            and context.citizen_id is not None
            and assurance is not None
            and assurance.citizen_id == context.citizen_id
            and assurance.state is AssuranceStatus.SIMULATED_VERIFIED
            and assurance.evidence_class is VerificationProvenance.SIMULATED
            and assurance.assurance_level == 2
            and assurance.expires_at is not None
            and assurance.expires_at > now
            and assurance.revoked_at is None
        )


def _allowed(permission: Permission | None) -> AuthorizationDecision:
    return AuthorizationDecision(
        permission=permission,
        allowed=True,
        code=DecisionCode.ALLOWED,
        explanation="The operation is permitted by current policy.",
    )


def _denied(
    permission: Permission | None,
    code: DecisionCode,
) -> AuthorizationDecision:
    explanations = {
        DecisionCode.UNKNOWN_OPERATION: "The operation is not recognized or permitted.",
        DecisionCode.AUTHENTICATION_REQUIRED: "Authentication is required.",
        DecisionCode.ACCOUNT_REQUIRED: "An active citizen account is required.",
        DecisionCode.ACCOUNT_INACTIVE: "The account cannot perform this operation.",
        DecisionCode.ROLE_NOT_AUTHORIZED: "The operation is not permitted.",
        DecisionCode.OWNERSHIP_REQUIRED: "A verified resource owner is required.",
        DecisionCode.OWNERSHIP_MISMATCH: "The resource is not owned by this account.",
        DecisionCode.ASSURANCE_REQUIRED: "Valid simulated assurance is required.",
        DecisionCode.ASSURANCE_INVALID: "The assurance record is not valid.",
        DecisionCode.RECENT_AUTHENTICATION_REQUIRED: "Recent authentication is required.",
        DecisionCode.SAFETY_POLICY_DENIED: "The prototype safety policy denied this operation.",
    }
    return AuthorizationDecision(
        permission=permission,
        allowed=False,
        code=code,
        explanation=explanations[code],
    )
