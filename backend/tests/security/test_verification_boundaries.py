from datetime import timedelta
from uuid import uuid4

import pytest
from google.api_core import exceptions as db_errors

from app.core.config.settings import Settings
from app.core.exceptions import (
    PermissionDeniedError,
    ResourceNotFoundError,
    ServiceUnavailableError,
)
from app.core.security.safety_policy import SafetyPolicy
from app.modules.verification.repository import FirestoreVerificationRepository
from app.modules.verification.schemas import VerificationRequest
from app.modules.verification.service import SimulatedVerificationService
from tests.unit.test_citizen_repository import NOW, Provider, build, transact


def _service(store, citizen_repository):
    return SimulatedVerificationService(
        FirestoreVerificationRepository(
            Provider(store),
            runner=transact,
            clock=lambda: NOW,
            event_retention_period=timedelta(days=30),
            idempotency_retention_period=timedelta(days=30),
            app_env="testing",
            demo_mode=True,
        ),
        citizen_repository,
        SafetyPolicy(Settings(_env_file=None, demo_mode=True)),
        clock=lambda: NOW,
    )


def test_authenticated_principal_without_initialized_account_cannot_verify():
    store, repository, principal, _ = build()
    with pytest.raises(ResourceNotFoundError):
        _service(store, repository).verify(
            principal,
            VerificationRequest(
                operation_id=uuid4(), scenario_id="demo_success_v1", confirm_simulation=True
            ),
        )
    assert store.values == {}


@pytest.mark.parametrize(
    "status",
    ["suspended", "disabled", "deletion_requested", "deleted", "anonymized"],
)
def test_every_inactive_account_state_is_denied(status):
    store, repository, principal, account_service = build()
    account_service.initialize(principal, language="en")
    account_key = next(key for key in store.values if key[0] == "citizen_accounts")
    account = store.values[account_key] | {"status": status}
    if status in {"deletion_requested", "deleted", "anonymized"}:
        account["deletion_request_id"] = str(uuid4())
        account["deletion_requested_at"] = NOW
    if status in {"deleted", "anonymized"}:
        account["deletion_completed_at"] = NOW
    store.values[account_key] = account
    with pytest.raises(PermissionDeniedError):
        _service(store, repository).verify(
            principal,
            VerificationRequest(
                operation_id=uuid4(), scenario_id="demo_success_v1", confirm_simulation=True
            ),
        )
    assert not any(collection == "verification_events" for collection, _ in store.values)


def test_unsupported_privileged_role_does_not_gain_simulation_permission():
    store, repository, principal, account_service = build()
    account_service.initialize(principal, language="en")
    account_key = next(key for key in store.values if key[0] == "citizen_accounts")
    store.values[account_key] = store.values[account_key] | {
        "permission_assignments": ["system_administrator"]
    }
    with pytest.raises(PermissionDeniedError):
        _service(store, repository).verify(
            principal,
            VerificationRequest(
                operation_id=uuid4(), scenario_id="demo_success_v1", confirm_simulation=True
            ),
        )


def test_same_operation_uuid_is_account_scoped_and_results_do_not_cross_accounts():
    store, repository, principal_a, account_service = build()
    account_service.initialize(principal_a, language="en")
    principal_b = principal_a.model_copy(update={"firebase_uid": "synthetic-citizen-b"})
    account_service.initialize(principal_b, language="en")
    service = _service(store, repository)
    operation_id = uuid4()
    request = VerificationRequest(
        operation_id=operation_id, scenario_id="demo_success_v1", confirm_simulation=True
    )
    response_a = service.verify(principal_a, request)
    response_b = service.verify(principal_b, request)
    assert response_a.operation_id == response_b.operation_id == operation_id
    operation_count = sum(collection == "verification_operations" for collection, _ in store.values)
    assert operation_count == 2
    assert len([1 for collection, _ in store.values if collection == "verification_events"]) == 4


def test_transaction_failure_leaves_no_partial_verification_writes():
    store, repository, principal, account_service = build()
    account_service.initialize(principal, language="en")
    before = dict(store.values)

    def fail_before_commit(client, callback):
        transaction = client.transaction()
        callback(transaction)
        raise db_errors.DeadlineExceeded("synthetic database failure")

    verification_repository = FirestoreVerificationRepository(
        Provider(store),
        runner=fail_before_commit,
        clock=lambda: NOW,
        event_retention_period=timedelta(days=30),
        idempotency_retention_period=timedelta(days=30),
        app_env="testing",
        demo_mode=True,
    )
    service = SimulatedVerificationService(
        verification_repository,
        repository,
        SafetyPolicy(Settings(_env_file=None, demo_mode=True)),
        clock=lambda: NOW,
    )
    with pytest.raises(ServiceUnavailableError):
        service.verify(
            principal,
            VerificationRequest(
                operation_id=uuid4(), scenario_id="demo_success_v1", confirm_simulation=True
            ),
        )
    assert store.values == before
