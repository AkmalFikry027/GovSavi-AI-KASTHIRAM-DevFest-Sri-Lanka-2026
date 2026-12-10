from copy import deepcopy
from datetime import timedelta
from threading import Barrier, Thread
from uuid import uuid4

import pytest
from google.api_core import exceptions as db_errors
from pydantic import ValidationError

from app.core.config.settings import Settings
from app.core.exceptions import (
    AuthenticationRequiredError,
    PermissionDeniedError,
    ResourceConflictError,
    ServiceUnavailableError,
)
from app.core.security.safety_policy import OperationDeniedError, SafetyPolicy
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.verification.provider import SyntheticOutcome, SyntheticVerificationProvider
from app.modules.verification.repository import FirestoreVerificationRepository
from app.modules.verification.schemas import VerificationRequest
from app.modules.verification.service import SimulatedVerificationService
from tests.unit.test_citizen_repository import NOW, Provider, build, transact


class CountingProvider(SyntheticVerificationProvider):
    calls = 0

    def verify(self, scenario_id):
        self.calls += 1
        return super().verify(scenario_id)


def test_fixed_provider_catalog_is_deterministic_and_unknown_fails_closed():
    provider = SyntheticVerificationProvider()
    assert provider.verify("demo_success_v1") is SyntheticOutcome.ACCEPTED
    assert provider.verify("demo_rejection_v1") is SyntheticOutcome.REJECTED
    assert provider.verify("demo_success_v1") is SyntheticOutcome.ACCEPTED
    with pytest.raises(ValueError, match="Unsupported synthetic scenario"):
        provider.verify("some-other-value")


def test_unapproved_missing_retention_policy_fails_before_firestore_access():
    from app.modules.verification.repository import FirestoreVerificationRepository

    class NeverClient:
        def get_client(self):
            raise AssertionError("retention policy must be checked before database access")

    repository = FirestoreVerificationRepository(NeverClient())
    with pytest.raises(ServiceUnavailableError):
        repository.persist(
            AuthenticatedPrincipal(
                firebase_uid="synthetic-user",
                issued_at=NOW,
                auth_time=NOW,
                expires_at=NOW + timedelta(hours=1),
                sign_in_provider="password",
            ),
            operation_id=uuid4(),
            scenario_id="demo_success_v1",
            outcome=SyntheticOutcome.ACCEPTED,
            attempt_id=uuid4(),
            event_ids=(uuid4(), uuid4(), uuid4()),
            at=NOW,
            authorization_check=lambda _records, _now: None,
        )


@pytest.mark.parametrize(
    "payload",
    [
        {"operation_id": str(uuid4()), "scenario_id": "demo_success_v1"},
        {
            "operation_id": str(uuid4()),
            "scenario_id": "demo_success_v1",
            "confirm_simulation": True,
            "firebase_uid": "synthetic",
        },
        {
            "operation_id": str(uuid4()),
            "scenario_id": "demo_success_v1",
            "confirm_simulation": True,
            "assurance_level": 3,
        },
        {
            "operation_id": str(uuid4()),
            "scenario_id": "demo_success_v1",
            "confirm_simulation": True,
            "issued_at": NOW.isoformat(),
        },
        {"operation_id": str(uuid4()), "scenario_id": "unapproved", "confirm_simulation": True},
    ],
)
def test_request_schema_rejects_missing_unknown_or_server_owned_fields(payload):
    with pytest.raises(ValidationError):
        VerificationRequest.model_validate(payload)


def _service(*, outcome_provider=None, now=NOW, demo_mode=True):
    store, citizen_repo, principal, account_service = build()
    account_service.initialize(principal, language="en")
    verifier_repo = FirestoreVerificationRepository(
        Provider(store),
        runner=transact,
        clock=lambda: now,
        event_retention_period=timedelta(days=30),
        idempotency_retention_period=timedelta(days=30),
        app_env="testing",
        demo_mode=demo_mode,
    )
    service = SimulatedVerificationService(
        verifier_repo,
        citizen_repo,
        SafetyPolicy(Settings(_env_file=None, demo_mode=demo_mode)),
        provider=outcome_provider,
        clock=lambda: now,
    )
    return store, citizen_repo, principal, service


def test_success_persists_level_two_provenance_expiry_and_events_atomically():
    provider = CountingProvider()
    store, _, principal, service = _service(outcome_provider=provider)
    operation_id = uuid4()
    response = service.verify(
        principal,
        VerificationRequest(
            operation_id=operation_id, scenario_id="demo_success_v1", confirm_simulation=True
        ),
    )
    assurance = next(v for (c, _), v in store.values.items() if c == "identity_assurance")
    events = [v for (c, _), v in store.values.items() if c == "verification_events"]
    results = [v for (c, _), v in store.values.items() if c == "verification_operations"]
    assert response.outcome == "simulated_verified" and response.currently_effective
    assert response.simulation_metadata.is_simulated
    assert provider.calls == 1
    assert assurance["assurance_level"] == 2
    assert assurance["evidence_class"] == "simulated"
    assert assurance["expires_at"] - assurance["issued_at"] == timedelta(hours=24)
    assert len(events) == 2 and len(results) == 1
    approved_deadline = NOW + timedelta(days=30)
    assert all(event["retention_until"] == approved_deadline for event in events)
    assert results[0]["retention_until"] == approved_deadline
    assert "citizen_id" not in response.model_dump()
    assert "scenario_id" not in response.model_dump()


def test_replay_does_not_duplicate_events_or_extend_expiry_and_conflict_is_rejected():
    store, _, principal, service = _service()
    operation_id = uuid4()
    request = VerificationRequest(
        operation_id=operation_id, scenario_id="demo_success_v1", confirm_simulation=True
    )
    first = service.verify(principal, request)
    original_deadlines = {
        (collection, key): record.get("retention_until")
        for (collection, key), record in store.values.items()
        if collection in {"verification_events", "verification_operations"}
    }
    second = service.verify(principal, request)
    assert first.expires_at == second.expires_at
    assert len([1 for (c, _) in store.values if c == "verification_events"]) == 2
    assert all(
        store.values[key].get("retention_until") == deadline
        for key, deadline in original_deadlines.items()
    )
    with pytest.raises(ResourceConflictError):
        service.verify(
            principal,
            VerificationRequest(
                operation_id=operation_id,
                scenario_id="demo_rejection_v1",
                confirm_simulation=True,
            ),
        )


def test_concurrent_duplicate_operations_commit_one_outcome():
    store, citizen_repository, principal, account_service = build()
    account_service.initialize(principal, language="en")
    barrier = Barrier(2)

    def contended_runner(client, callback):
        first = True
        for _ in range(5):
            transaction = client.transaction()
            result = callback(transaction)
            if first:
                first = False
                barrier.wait(timeout=3)
            try:
                transaction.commit()
                return result
            except db_errors.Aborted:
                continue
        raise AssertionError("synthetic contention retry exhausted")

    repository = FirestoreVerificationRepository(
        Provider(store),
        runner=contended_runner,
        clock=lambda: NOW,
        event_retention_period=timedelta(days=30),
        idempotency_retention_period=timedelta(days=30),
        app_env="testing",
        demo_mode=True,
    )
    service = SimulatedVerificationService(
        repository,
        citizen_repository,
        SafetyPolicy(Settings(_env_file=None, demo_mode=True)),
        clock=lambda: NOW,
    )
    request = VerificationRequest(
        operation_id=uuid4(), scenario_id="demo_success_v1", confirm_simulation=True
    )
    responses, errors = [], []

    def call():
        try:
            responses.append(service.verify(principal, request))
        except Exception as error:
            errors.append(error)

    threads = [Thread(target=call), Thread(target=call)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5)
    assert not any(thread.is_alive() for thread in threads)
    assert errors == []
    assert len(responses) == 2 and responses[0] == responses[1]
    assert sum(collection == "verification_operations" for collection, _ in store.values) == 1
    assert sum(collection == "verification_events" for collection, _ in store.values) == 2


def test_transaction_retry_preserves_retention_timestamps_and_operation_ids():
    store, citizen_repository, principal, account_service = build()
    account_service.initialize(principal, language="en")
    transaction_writes = []

    def retry_once(client, callback):
        first_transaction = client.transaction()
        callback(first_transaction)
        transaction_writes.append(deepcopy(first_transaction.pending))
        retry_transaction = client.transaction()
        result = callback(retry_transaction)
        transaction_writes.append(deepcopy(retry_transaction.pending))
        retry_transaction.commit()
        return result

    repository = FirestoreVerificationRepository(
        Provider(store),
        runner=retry_once,
        clock=lambda: NOW,
        event_retention_period=timedelta(days=30),
        idempotency_retention_period=timedelta(days=30),
        app_env="testing",
        demo_mode=True,
    )
    service = SimulatedVerificationService(
        repository,
        citizen_repository,
        SafetyPolicy(Settings(_env_file=None, demo_mode=True)),
        clock=lambda: NOW,
    )
    response = service.verify(
        principal,
        VerificationRequest(
            operation_id=uuid4(), scenario_id="demo_success_v1", confirm_simulation=True
        ),
    )
    assert response.currently_effective
    assert transaction_writes[0] == transaction_writes[1]
    assert len(transaction_writes[0]) == 4


def test_rejection_grants_no_assurance_and_valid_assurance_retry_is_denied():
    store, citizen_repo, principal, service = _service()
    rejected = service.verify(
        principal,
        VerificationRequest(
            operation_id=uuid4(), scenario_id="demo_rejection_v1", confirm_simulation=True
        ),
    )
    assurance = next(v for (c, _), v in store.values.items() if c == "identity_assurance")
    assert rejected.outcome == "rejected" and not rejected.currently_effective
    assert assurance["state"] == "rejected" and assurance["assurance_level"] == 0

    successful_service = SimulatedVerificationService(
        FirestoreVerificationRepository(
            Provider(store),
            runner=transact,
            clock=lambda: NOW,
            event_retention_period=timedelta(days=30),
            idempotency_retention_period=timedelta(days=30),
            app_env="testing",
            demo_mode=True,
        ),
        citizen_repo,
        SafetyPolicy(Settings(_env_file=None, demo_mode=True)),
        clock=lambda: NOW,
    )
    successful_service.verify(
        principal,
        VerificationRequest(
            operation_id=uuid4(), scenario_id="demo_success_v1", confirm_simulation=True
        ),
    )
    with pytest.raises(ResourceConflictError):
        successful_service.verify(
            principal,
            VerificationRequest(
                operation_id=uuid4(), scenario_id="demo_success_v1", confirm_simulation=True
            ),
        )


def test_exact_five_minute_authentication_boundary_is_accepted():
    _, _, principal, service = _service(now=NOW + timedelta(minutes=5))
    response = service.verify(
        principal,
        VerificationRequest(
            operation_id=uuid4(), scenario_id="demo_success_v1", confirm_simulation=True
        ),
    )
    assert response.currently_effective


def test_replayed_historical_success_is_not_current_after_expiration():
    now = [NOW]
    store, account_repo, principal, account_service = build()
    account_service.initialize(principal, language="en")
    from app.modules.verification.repository import FirestoreVerificationRepository
    from app.modules.verification.service import SimulatedVerificationService

    service = SimulatedVerificationService(
        FirestoreVerificationRepository(
            Provider(store),
            runner=transact,
            clock=lambda: now[0],
            event_retention_period=timedelta(days=30),
            idempotency_retention_period=timedelta(days=30),
            app_env="testing",
            demo_mode=True,
        ),
        account_repo,
        SafetyPolicy(Settings(_env_file=None, demo_mode=True)),
        clock=lambda: now[0],
    )
    request = VerificationRequest(
        operation_id=uuid4(), scenario_id="demo_success_v1", confirm_simulation=True
    )
    service.verify(principal, request)
    now[0] = NOW + timedelta(hours=24)
    refreshed = AuthenticatedPrincipal(
        firebase_uid=principal.firebase_uid,
        issued_at=now[0],
        auth_time=now[0],
        expires_at=now[0] + timedelta(hours=1),
        sign_in_provider="password",
    )
    replay = service.verify(refreshed, request)
    assert replay.outcome == "simulated_verified"
    assert replay.expires_at == now[0]
    assert not replay.currently_effective
    now[0] = NOW + timedelta(days=30)
    retention_expired_principal = AuthenticatedPrincipal(
        firebase_uid=principal.firebase_uid,
        issued_at=now[0],
        auth_time=now[0],
        expires_at=now[0] + timedelta(hours=1),
        sign_in_provider="password",
    )
    with pytest.raises(ResourceConflictError):
        service.verify(retention_expired_principal, request)


def test_transaction_rereads_account_lifecycle_before_writing():
    store, citizen_repo, principal, _ = _service()
    account_key = next(key for key in store.values if key[0] == "citizen_accounts")
    original_account = store.values[account_key]

    def suspend_before_transaction(client, callback):
        store.values[account_key] = original_account | {"status": "suspended"}
        return transact(client, callback)

    from app.modules.verification.repository import FirestoreVerificationRepository

    repository = FirestoreVerificationRepository(
        Provider(store),
        runner=suspend_before_transaction,
        clock=lambda: NOW,
        event_retention_period=timedelta(days=30),
        idempotency_retention_period=timedelta(days=30),
        app_env="testing",
        demo_mode=True,
    )
    service = SimulatedVerificationService(
        repository,
        citizen_repo,
        SafetyPolicy(Settings(_env_file=None, demo_mode=True)),
        clock=lambda: NOW,
    )
    with pytest.raises(PermissionDeniedError):
        service.verify(
            principal,
            VerificationRequest(
                operation_id=uuid4(), scenario_id="demo_success_v1", confirm_simulation=True
            ),
        )
    assert not any(collection == "verification_events" for collection, _ in store.values)
    assert not any(collection == "verification_operations" for collection, _ in store.values)


def test_stale_authentication_and_demo_mode_disabled_are_denied():
    _, _, principal, service = _service(now=NOW + timedelta(minutes=5, microseconds=1))
    with pytest.raises(AuthenticationRequiredError):
        service.verify(
            principal,
            VerificationRequest(
                operation_id=uuid4(), scenario_id="demo_success_v1", confirm_simulation=True
            ),
        )
    _, _, principal, service = _service(demo_mode=False)
    with pytest.raises(OperationDeniedError):
        service.verify(
            principal,
            VerificationRequest(
                operation_id=uuid4(), scenario_id="demo_success_v1", confirm_simulation=True
            ),
        )
