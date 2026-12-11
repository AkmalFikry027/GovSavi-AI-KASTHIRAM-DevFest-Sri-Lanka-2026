"""Deterministic authorization policy tests with synthetic principals and accounts."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.exceptions import AuthenticationRequiredError, PermissionDeniedError
from app.core.security.authorization import (
    AuthorizationContext,
    AuthorizationPolicy,
    DecisionCode,
    Permission,
)
from app.core.security.safety_policy import OperationDeniedError, SafetyPolicy
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.identity.models import IdentityAssurance
from app.modules.users.models import CitizenAccount, CitizenProfile, FirebaseUIDBinding
from app.modules.users.repository import AccountRecords
from app.shared.schemas.domain import AccountRole, AccountStatus, SupportedLanguage

NOW = datetime(2026, 12, 7, 12, tzinfo=UTC)


def principal(*, uid="synthetic-uid-a", auth_time=None, issued_at=None):
    return AuthenticatedPrincipal(
        firebase_uid=uid,
        auth_time=auth_time or NOW,
        issued_at=issued_at or NOW,
        expires_at=NOW + timedelta(hours=1),
        sign_in_provider="password",
    )


def records(
    *,
    subject=None,
    citizen_id=None,
    status=AccountStatus.ACTIVE,
    roles=frozenset({AccountRole.CITIZEN}),
    assurance=None,
):
    subject = subject or principal()
    citizen_id = citizen_id or uuid4()
    account = CitizenAccount(
        citizen_id=citizen_id,
        status=status,
        permission_assignments=roles,
        created_at=NOW - timedelta(days=1),
        updated_at=NOW,
        deletion_request_id=(
            uuid4()
            if status
            in {AccountStatus.DELETION_REQUESTED, AccountStatus.DELETED, AccountStatus.ANONYMIZED}
            else None
        ),
        deletion_requested_at=(
            NOW - timedelta(minutes=1)
            if status
            in {AccountStatus.DELETION_REQUESTED, AccountStatus.DELETED, AccountStatus.ANONYMIZED}
            else None
        ),
        deletion_completed_at=(
            NOW if status in {AccountStatus.DELETED, AccountStatus.ANONYMIZED} else None
        ),
    )
    profile = CitizenProfile(
        citizen_id=citizen_id,
        preferred_language=SupportedLanguage.ENGLISH,
        created_at=account.created_at,
        updated_at=NOW,
    )
    binding = FirebaseUIDBinding(
        firebase_uid=subject.firebase_uid,
        citizen_id=citizen_id,
        created_at=account.created_at,
    )
    assurance = assurance or IdentityAssurance(citizen_id=citizen_id, updated_at=NOW)
    return AccountRecords(binding, account, profile, assurance)


def context_for(**kwargs):
    data = records(**kwargs)
    subject = kwargs.get("subject") or principal()
    return AuthorizationContext.from_account_records(subject, data), data


def policy(*, demo_mode=True, clock=lambda: NOW):
    return AuthorizationPolicy(
        SafetyPolicy(Settings(_env_file=None, demo_mode=demo_mode)), clock=clock
    )


def test_guest_public_operations_and_account_initialization_rules():
    evaluator = policy()
    guest = AuthorizationContext.guest()
    assert evaluator.evaluate(guest, Permission.PUBLIC_SERVICE_DISCOVERY).allowed
    assert evaluator.evaluate(guest, Permission.AI_ASSISTANCE).allowed
    assert (
        evaluator.evaluate(guest, Permission.PROFILE_READ_SELF).code
        is DecisionCode.AUTHENTICATION_REQUIRED
    )
    anonymous_authenticated = AuthorizationContext.authenticated(principal())
    assert evaluator.evaluate(anonymous_authenticated, Permission.ACCOUNT_INITIALIZE).allowed
    assert (
        evaluator.evaluate(anonymous_authenticated, Permission.PROFILE_READ_SELF).code
        is DecisionCode.ACCOUNT_REQUIRED
    )


@pytest.mark.parametrize(
    "permission",
    [
        Permission.PROFILE_READ_SELF,
        Permission.PROFILE_UPDATE_SELF,
        Permission.APPLICATION_PREPARE_SELF,
    ],
)
def test_active_citizen_gets_only_explicit_self_service_permissions(permission):
    context, _ = context_for()
    assert policy().evaluate(context, permission).allowed


def test_personal_application_persistence_requires_server_loaded_owner():
    context, data = context_for()
    evaluator = policy()
    assert (
        evaluator.evaluate(context, Permission.APPLICATION_PERSIST_SELF).code
        is DecisionCode.OWNERSHIP_REQUIRED
    )
    assert evaluator.evaluate(
        context, Permission.APPLICATION_PERSIST_SELF, resource_owner_id=data.account.citizen_id
    ).allowed
    assert evaluator.evaluate_ownership(context, uuid4()).code is DecisionCode.OWNERSHIP_MISMATCH
    assert evaluator.evaluate_ownership(context, None).code is DecisionCode.OWNERSHIP_REQUIRED


def test_unknown_permissions_and_client_role_claims_never_grant_access():
    evaluator = policy()
    guest = AuthorizationContext.guest()
    assert (
        evaluator.evaluate(guest, "future.unregistered.permission").code
        is DecisionCode.UNKNOWN_OPERATION
    )
    subject = principal()
    with pytest.raises(ValidationError):
        AuthenticatedPrincipal.model_validate(
            subject.model_dump() | {"roles": ["system_administrator"]}
        )
    assert (
        evaluator.evaluate(
            AuthorizationContext.authenticated(subject), Permission.ADMINISTRATOR_ACCESS
        ).code
        is DecisionCode.ROLE_NOT_AUTHORIZED
    )


@pytest.mark.parametrize(
    "role",
    [
        AccountRole.AUTHORIZED_REPRESENTATIVE,
        AccountRole.RESTRICTED_SUPPORT_OPERATOR,
        AccountRole.SYSTEM_ADMINISTRATOR,
    ],
)
def test_unimplemented_privileged_roles_do_not_gain_citizen_or_bypass_permissions(role):
    context, _ = context_for(roles=frozenset({role}))
    result = policy().evaluate(context, Permission.PROFILE_READ_SELF)
    assert result.code is DecisionCode.ROLE_NOT_AUTHORIZED
    with pytest.raises(PermissionDeniedError):
        policy().require(context, Permission.PROFILE_READ_SELF)


@pytest.mark.parametrize(
    "status",
    [
        AccountStatus.SUSPENDED,
        AccountStatus.DISABLED,
        AccountStatus.DELETION_REQUESTED,
        AccountStatus.DELETED,
        AccountStatus.ANONYMIZED,
        AccountStatus.INITIALIZING,
    ],
)
def test_inactive_lifecycle_blocks_ordinary_operations_and_bootstrap(status):
    context, _ = context_for(status=status)
    evaluator = policy()
    assert (
        evaluator.evaluate(context, Permission.PROFILE_READ_SELF).code
        is DecisionCode.ACCOUNT_INACTIVE
    )
    assert (
        evaluator.evaluate(context, Permission.ACCOUNT_INITIALIZE).code
        is DecisionCode.ACCOUNT_INACTIVE
    )


def test_documented_suspended_deletion_exception_is_recent_auth_gated():
    active_context, _ = context_for()
    assert policy().evaluate(active_context, Permission.ACCOUNT_DELETE_REQUEST_SELF).allowed
    assert policy().evaluate(active_context, Permission.SESSION_REVOKE_SELF).allowed
    context, _ = context_for(status=AccountStatus.SUSPENDED)
    assert policy().evaluate(context, Permission.ACCOUNT_DELETE_REQUEST_SELF).allowed
    old_subject = principal(auth_time=NOW - timedelta(minutes=5, microseconds=1))
    old_context, _ = context_for(subject=old_subject, status=AccountStatus.SUSPENDED)
    assert (
        policy().evaluate(old_context, Permission.ACCOUNT_DELETE_REQUEST_SELF).code
        is DecisionCode.RECENT_AUTHENTICATION_REQUIRED
    )


def test_review_confirmation_requires_current_synthetic_assurance_and_recent_authentication():
    citizen_id = uuid4()
    subject = principal()
    assurance = IdentityAssurance.simulated(
        citizen_id=citizen_id,
        attempt_id=uuid4(),
        at=NOW,
    )
    context, _ = context_for(subject=subject, citizen_id=citizen_id, assurance=assurance)
    evaluator = policy()
    assert evaluator.evaluate(
        context,
        Permission.APPLICATION_REVIEW_CONFIRM_SELF,
        resource_owner_id=citizen_id,
    ).allowed

    stale_subject = principal(auth_time=NOW - timedelta(minutes=5, microseconds=1))
    stale_context, _ = context_for(
        subject=stale_subject,
        citizen_id=citizen_id,
        assurance=assurance,
    )
    assert (
        evaluator.evaluate(
            stale_context,
            Permission.APPLICATION_REVIEW_CONFIRM_SELF,
            resource_owner_id=citizen_id,
        ).code
        is DecisionCode.RECENT_AUTHENTICATION_REQUIRED
    )


def test_context_factory_rejects_uid_and_record_ownership_mismatch():
    subject = principal(uid="expected-uid")
    records_with_other_uid = records(subject=principal(uid="other-uid"))
    with pytest.raises(PermissionDeniedError):
        AuthorizationContext.from_account_records(subject, records_with_other_uid)

    data = records(subject=subject)
    mismatched_profile = data.profile.model_copy(update={"citizen_id": uuid4()})
    inconsistent_records = replace(data, profile=mismatched_profile)
    with pytest.raises(PermissionDeniedError):
        AuthorizationContext.from_account_records(subject, inconsistent_records)


def test_context_rejects_mismatched_assurance_ownership():
    citizen_id = uuid4()
    assurance = IdentityAssurance(citizen_id=uuid4(), updated_at=NOW)
    data = records(citizen_id=citizen_id, assurance=assurance)
    with pytest.raises(PermissionDeniedError):
        AuthorizationContext.from_account_records(principal(), data)


def test_simulated_assurance_satisfies_only_current_simulated_operation():
    citizen_id = uuid4()
    assurance = IdentityAssurance.simulated(
        citizen_id=citizen_id,
        attempt_id=uuid4(),
        at=NOW - timedelta(hours=1),
    )
    context, data = context_for(citizen_id=citizen_id, assurance=assurance)
    evaluator = policy()
    assert evaluator.evaluate(
        context,
        Permission.APPLICATION_SUBMIT_SIMULATED,
        resource_owner_id=data.account.citizen_id,
    ).allowed
    assert (
        evaluator.evaluate(context, Permission.IDENTITY_VERIFY_REAL).code
        is DecisionCode.SAFETY_POLICY_DENIED
    )


def test_unverified_expired_and_revoked_assurance_fail_closed_at_exact_boundary():
    citizen_id = uuid4()
    owner = uuid4()
    unverified, unverified_records = context_for(citizen_id=citizen_id)
    evaluator = policy()
    assert (
        evaluator.evaluate(
            unverified,
            Permission.APPLICATION_SUBMIT_SIMULATED,
            resource_owner_id=unverified_records.account.citizen_id,
        ).code
        is DecisionCode.ASSURANCE_REQUIRED
    )

    issued = NOW - timedelta(hours=24)
    expired_assurance = IdentityAssurance.simulated(
        citizen_id=citizen_id, attempt_id=uuid4(), at=issued
    )
    expired, expired_records = context_for(citizen_id=citizen_id, assurance=expired_assurance)
    assert (
        evaluator.evaluate(
            expired,
            Permission.APPLICATION_SUBMIT_SIMULATED,
            resource_owner_id=expired_records.account.citizen_id,
        ).code
        is DecisionCode.ASSURANCE_INVALID
    )

    revoked_data = IdentityAssurance.simulated(
        citizen_id=owner, attempt_id=uuid4(), at=NOW - timedelta(hours=1)
    ).model_dump() | {
        "state": "revoked",
        "assurance_level": 0,
        "revoked_at": NOW,
        "updated_at": NOW,
        "reason_code": "evidence_revoked",
    }
    revoked = IdentityAssurance.model_validate(revoked_data)
    revoked_context, revoked_records = context_for(citizen_id=owner, assurance=revoked)
    assert (
        evaluator.evaluate(
            revoked_context,
            Permission.APPLICATION_SUBMIT_SIMULATED,
            resource_owner_id=revoked_records.account.citizen_id,
        ).code
        is DecisionCode.ASSURANCE_INVALID
    )


@pytest.mark.parametrize(
    "permission",
    [
        Permission.IDENTITY_VERIFY_REAL,
        Permission.APPLICATION_SUBMIT_REAL,
        Permission.PAYMENT_REAL,
        Permission.CITIZEN_DATA_TRANSFER,
    ],
)
def test_real_world_operations_are_denied_even_for_active_privileged_citizen(permission):
    context, _ = context_for(
        roles=frozenset({AccountRole.CITIZEN, AccountRole.SYSTEM_ADMINISTRATOR})
    )
    decision = policy().evaluate(context, permission)
    assert not decision.allowed
    assert decision.code is DecisionCode.SAFETY_POLICY_DENIED
    with pytest.raises(OperationDeniedError):
        policy().require(context, permission)


def test_simulated_operations_require_demo_mode_and_recent_authentication():
    context, _ = context_for()
    disabled_demo = policy(demo_mode=False)
    assert (
        disabled_demo.evaluate(context, Permission.IDENTITY_VERIFY_SIMULATED).code
        is DecisionCode.SAFETY_POLICY_DENIED
    )
    stale = principal(auth_time=NOW - timedelta(minutes=5, microseconds=1))
    stale_context, _ = context_for(subject=stale)
    assert (
        policy().evaluate(stale_context, Permission.IDENTITY_VERIFY_SIMULATED).code
        is DecisionCode.RECENT_AUTHENTICATION_REQUIRED
    )
    exact_boundary = principal(auth_time=NOW - timedelta(minutes=5))
    fresh_context, _ = context_for(subject=exact_boundary)
    assert policy().evaluate(fresh_context, Permission.IDENTITY_VERIFY_SIMULATED).allowed


def test_fresh_authentication_cannot_override_inactive_status_or_owner_mismatch():
    context, data = context_for(status=AccountStatus.SUSPENDED)
    assert (
        policy()
        .evaluate(
            context,
            Permission.APPLICATION_PERSIST_SELF,
            resource_owner_id=data.account.citizen_id,
        )
        .code
        is DecisionCode.ACCOUNT_INACTIVE
    )
    active, _ = context_for()
    assert policy().evaluate_ownership(active, uuid4()).code is DecisionCode.OWNERSHIP_MISMATCH


def test_enforcement_maps_absent_auth_to_401_and_other_denials_to_403():
    evaluator = policy()
    with pytest.raises(AuthenticationRequiredError):
        evaluator.require(AuthorizationContext.guest(), Permission.PROFILE_READ_SELF)
    context, _ = context_for()
    with pytest.raises(PermissionDeniedError):
        evaluator.require(context, "unknown.permission")
