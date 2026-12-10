"""Security regressions for non-overridable authorization layers."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.core.config import Settings
from app.core.exceptions import PermissionDeniedError
from app.core.security.authorization import AuthorizationContext, AuthorizationPolicy, Permission
from app.core.security.safety_policy import OperationDeniedError, SafetyPolicy
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.identity.models import IdentityAssurance
from app.modules.users.models import CitizenAccount, CitizenProfile, FirebaseUIDBinding
from app.modules.users.repository import AccountRecords
from app.shared.schemas.domain import AccountRole, AccountStatus, SupportedLanguage

NOW = datetime(2026, 12, 7, tzinfo=UTC)


def citizen_context(roles=frozenset({AccountRole.CITIZEN}), status=AccountStatus.ACTIVE):
    uid, citizen_id = "synthetic-security-principal", uuid4()
    principal = AuthenticatedPrincipal(
        firebase_uid=uid,
        issued_at=NOW,
        auth_time=NOW,
        expires_at=NOW + timedelta(hours=1),
        sign_in_provider="password",
    )
    account = CitizenAccount(
        citizen_id=citizen_id,
        status=status,
        permission_assignments=roles,
        created_at=NOW,
        updated_at=NOW,
    )
    profile = CitizenProfile(
        citizen_id=citizen_id,
        preferred_language=SupportedLanguage.ENGLISH,
        created_at=NOW,
        updated_at=NOW,
    )
    binding = FirebaseUIDBinding(firebase_uid=uid, citizen_id=citizen_id, created_at=NOW)
    assurance = IdentityAssurance(citizen_id=citizen_id, updated_at=NOW)
    return AuthorizationContext.from_account_records(
        principal, AccountRecords(binding, account, profile, assurance)
    )


def test_no_privileged_role_can_access_another_owners_resource():
    policy = AuthorizationPolicy(SafetyPolicy(Settings(_env_file=None)), clock=lambda: NOW)
    owner_context = citizen_context()
    other = citizen_context()
    assert policy.evaluate_ownership(owner_context, owner_context.citizen_id).allowed
    assert not policy.evaluate_ownership(owner_context, other.citizen_id).allowed
    for role in (
        AccountRole.AUTHORIZED_REPRESENTATIVE,
        AccountRole.RESTRICTED_SUPPORT_OPERATOR,
        AccountRole.SYSTEM_ADMINISTRATOR,
    ):
        privileged = citizen_context(frozenset({role}))
        with pytest.raises(PermissionDeniedError):
            policy.require_resource_ownership(privileged, privileged.citizen_id)
    suspended = citizen_context(status=AccountStatus.SUSPENDED)
    with pytest.raises(PermissionDeniedError):
        policy.require_resource_ownership(suspended, suspended.citizen_id)


def test_safety_denial_cannot_be_overridden_by_citizen_and_admin_roles():
    evaluator = AuthorizationPolicy(SafetyPolicy(Settings(_env_file=None)), clock=lambda: NOW)
    context = citizen_context(
        roles=frozenset({AccountRole.CITIZEN, AccountRole.SYSTEM_ADMINISTRATOR})
    )
    with pytest.raises(OperationDeniedError):
        evaluator.require(context, Permission.APPLICATION_SUBMIT_REAL)
    with pytest.raises(OperationDeniedError):
        evaluator.require(context, Permission.PAYMENT_REAL)
