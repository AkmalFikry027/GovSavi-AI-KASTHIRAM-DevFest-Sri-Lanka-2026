"""Repository and service tests use an in-memory transaction double, never Firestore."""

from datetime import UTC, datetime
from threading import Barrier, Lock, Thread
from uuid import uuid4

import pytest
from google.api_core import exceptions as db_errors
from pydantic import TypeAdapter, ValidationError

from app.core.exceptions import (
    PermissionDeniedError,
    ResourceConflictError,
    ResourceNotFoundError,
    ServiceUnavailableError,
)
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.users.firestore_repository import (
    Collection,
    FirestoreCitizenRepository,
    run_transaction,
    uid_document_id,
)
from app.modules.users.schemas import ProfileUpdateRequest
from app.modules.users.service import CitizenAccountService
from app.shared.schemas.domain import AccountStatus, FirebaseUID, SupportedLanguage

NOW = datetime(2026, 12, 7, tzinfo=UTC)
UID = "test/firebase:uid/with unsafe path chars"


class Snapshot:
    def __init__(self, value):
        self.exists = value is not None
        self.value = value

    def to_dict(self):
        return self.value


class Store:
    def __init__(self):
        self.values = {}
        self.version = 0
        self.lock = Lock()
        self.read_error = None

    def collection(self, name):
        return CollectionRef(self, name)

    def transaction(self):
        return Transaction(self)


class CollectionRef:
    def __init__(self, store, name):
        self.store, self.name = store, name

    def document(self, key):
        return DocumentRef(self.store, self.name, key)


class DocumentRef:
    def __init__(self, store, collection, key):
        self.store, self.key = store, (collection, key)

    def get(self, *, transaction=None):
        if self.store.read_error is not None:
            raise self.store.read_error
        if transaction is not None and transaction.has_writes:
            raise AssertionError("Firestore transaction read attempted after a write")
        values = transaction.base if transaction is not None else self.store.values
        return Snapshot(values.get(self.key))


class Transaction:
    def __init__(self, store):
        with store.lock:
            self.store = store
            self.base = dict(store.values)
            self.start_version = store.version
        self.pending, self.creates, self.has_writes = {}, set(), False

    def create(self, reference, document_data):
        self.has_writes = True
        self.pending[reference.key] = document_data
        self.creates.add(reference.key)

    def set(self, reference, document_data):
        self.has_writes = True
        self.pending[reference.key] = document_data

    def commit(self):
        with self.store.lock:
            if self.store.version != self.start_version:
                raise db_errors.Aborted("transaction contention marker")
            if any(key in self.store.values for key in self.creates):
                raise db_errors.AlreadyExists("create precondition marker")
            self.store.values.update(self.pending)
            self.store.version += 1


class Provider:
    def __init__(self, client):
        self.client = client
        self.calls = 0

    def get_client(self):
        self.calls += 1
        return self.client


def transact(client, callback):
    for _ in range(5):
        tx = client.transaction()
        result = callback(tx)
        try:
            tx.commit()
            return result
        except db_errors.Aborted:
            continue
    raise db_errors.RetryError(
        "transaction retry exhaustion marker", db_errors.Aborted("contention marker")
    )


def build():
    store = Store()
    repo = FirestoreCitizenRepository(Provider(store), runner=transact)
    principal = AuthenticatedPrincipal(
        firebase_uid=UID,
        issued_at=NOW,
        auth_time=NOW,
        expires_at=datetime(2026, 12, 7, 1, tzinfo=UTC),
        sign_in_provider="password",
    )
    service = CitizenAccountService(repo, clock=lambda: NOW)
    return store, repo, principal, service


def test_uid_document_id_is_deterministic_fixed_length_and_path_safe():
    key = uid_document_id(TypeAdapter(FirebaseUID).validate_python(UID))
    assert key == uid_document_id(UID)
    assert key.startswith("v1_") and len(key) == 67
    assert "/" not in key and ":" not in key


def test_initialization_atomically_creates_account_profile_binding_assurance_and_events():
    store, _, principal, service = build()
    response = service.initialize(principal, language=SupportedLanguage.SINHALA)
    assert response.preferred_language == "si"
    assert len(store.values) == 6
    account = next(v for (c, _), v in store.values.items() if c == Collection.ACCOUNTS)
    assurance = next(v for (c, _), v in store.values.items() if c == Collection.ASSURANCE)
    binding = next(v for (c, _), v in store.values.items() if c == Collection.BINDINGS)
    assert account["status"] == AccountStatus.ACTIVE.value
    assert account["permission_assignments"] == ["citizen"]
    assert assurance["state"] == "unverified"
    assert binding["firebase_uid"] == UID
    assert sum(c == Collection.LIFECYCLE for c, _ in store.values) == 2


def test_repeated_initialization_returns_the_same_account_without_overwriting():
    store, repo, principal, service = build()
    first = service.initialize(principal, language=SupportedLanguage.ENGLISH)
    original = dict(store.values)
    second = service.initialize(principal, language=SupportedLanguage.TAMIL)
    assert second == first
    assert store.values == original
    assert repo.get_binding(UID).firebase_uid == UID


def test_concurrent_initialization_commits_exactly_one_account():
    store = Store()
    barrier = Barrier(2)

    def concurrent_runner(client, callback):
        attempted = False
        for _ in range(5):
            tx = client.transaction()
            result = callback(tx)
            if not attempted:
                attempted = True
                barrier.wait(timeout=3)
            try:
                tx.commit()
                return result
            except db_errors.Aborted:
                continue
        raise db_errors.RetryError(
            "concurrent retry exhaustion marker", db_errors.Aborted("contention marker")
        )

    repo = FirestoreCitizenRepository(Provider(store), runner=concurrent_runner)
    principals = [build()[2] for _ in range(2)]
    service = CitizenAccountService(repo, clock=lambda: NOW)
    responses, errors = [], []

    def initialize():
        try:
            responses.append(service.initialize(principals[0], language=SupportedLanguage.ENGLISH))
        except Exception as error:  # test captures thread failures for assertion below
            errors.append(error)

    threads = [Thread(target=initialize), Thread(target=initialize)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5)
    assert not any(thread.is_alive() for thread in threads)
    assert errors == []
    assert len(responses) == 2 and responses[0] == responses[1]
    assert sum(c == Collection.ACCOUNTS for c, _ in store.values) == 1
    assert sum(c == Collection.BINDINGS for c, _ in store.values) == 1
    assert sum(c == Collection.LIFECYCLE for c, _ in store.values) == 2


def test_retry_callback_uses_stable_account_event_ids_and_timestamps():
    store = Store()
    captures = []

    def retry_once(client, callback):
        first = client.transaction()
        result = callback(first)
        captures.append(dict(first.pending))
        second = client.transaction()
        retried_result = callback(second)
        captures.append(dict(second.pending))
        second.commit()
        assert result == retried_result
        return retried_result

    repo = FirestoreCitizenRepository(Provider(store), runner=retry_once)
    account_id = TypeAdapter(FirebaseUID).validate_python(UID)
    citizen_id, event_ids = uuid4(), (uuid4(), uuid4())
    records = repo.initialize(
        account_id,
        citizen_id=citizen_id,
        event_ids=event_ids,
        language=SupportedLanguage.TAMIL,
        at=NOW,
    )
    assert captures[0] == captures[1]
    assert records.account.citizen_id == citizen_id
    assert records.binding.created_at == NOW
    assert len(store.values) == 6


def test_create_preconditions_and_precommit_failure_leave_no_partial_writes():
    store, repo, principal, service = build()
    service.initialize(principal, language=SupportedLanguage.ENGLISH)
    committed = dict(store.values)
    # A retry with a new candidate ID still cannot overwrite an orphaned collision.
    orphan_store = Store()
    candidate_id = uuid4()
    key = (Collection.ACCOUNTS.value, str(candidate_id))
    orphan_store.values[key] = {"synthetic": "preexisting-collision"}
    orphan_repo = FirestoreCitizenRepository(Provider(orphan_store), runner=transact)
    with pytest.raises(ResourceConflictError):
        orphan_repo.initialize(
            UID,
            citizen_id=candidate_id,
            event_ids=(uuid4(), uuid4()),
            language=SupportedLanguage.ENGLISH,
            at=NOW,
        )
    assert orphan_store.values == {key: {"synthetic": "preexisting-collision"}}

    empty = Store()

    def fail_before_commit(client, callback):
        tx = client.transaction()
        callback(tx)
        raise db_errors.DeadlineExceeded("synthetic deadline marker")

    failing_repo = FirestoreCitizenRepository(Provider(empty), runner=fail_before_commit)
    with pytest.raises(ServiceUnavailableError):
        failing_repo.initialize(
            UID,
            citizen_id=candidate_id,
            event_ids=(uuid4(), uuid4()),
            language=SupportedLanguage.ENGLISH,
            at=NOW,
        )
    assert empty.values == {}
    assert store.values == committed


def test_sdk_retry_exhaustion_is_mapped_to_safe_service_unavailable(monkeypatch):
    def exhaust(_callback):
        def run(_transaction):
            raise ValueError("SDK retry limit reached") from db_errors.Aborted(
                "sensitive contention detail"
            )

        return run

    monkeypatch.setattr("app.modules.users.firestore_repository.transactional", exhaust)
    with pytest.raises(ServiceUnavailableError) as raised:
        run_transaction(Store(), lambda _tx: None)
    assert "sensitive contention detail" not in str(raised.value)
    assert "retry limit" not in str(raised.value)


@pytest.mark.parametrize("status", ["suspended", "disabled"])
def test_non_active_account_cannot_reinitialize_or_read_profile(status):
    store, _, principal, service = build()
    service.initialize(principal, language=SupportedLanguage.ENGLISH)
    key, account = next((k, v) for k, v in store.values.items() if k[0] == Collection.ACCOUNTS)
    account["status"] = status
    store.values[key] = account
    with pytest.raises(PermissionDeniedError):
        service.initialize(principal, language=SupportedLanguage.ENGLISH)
    with pytest.raises(PermissionDeniedError):
        service.get_profile(principal)


@pytest.mark.parametrize("status", ["deletion_requested", "deleted"])
def test_deletion_lifecycle_records_fail_closed_for_ordinary_access(status):
    store, _, principal, service = build()
    service.initialize(principal, language=SupportedLanguage.ENGLISH)
    key, account = next((k, v) for k, v in store.values.items() if k[0] == Collection.ACCOUNTS)
    account.update(status=status, deletion_request_id="2a7a5f04-2e08-443b-b80c-fb8e5b6e1172")
    account["deletion_requested_at"] = NOW
    if status == "deleted":
        account["deletion_completed_at"] = NOW
    store.values[key] = account
    with pytest.raises(PermissionDeniedError):
        service.initialize(principal, language=SupportedLanguage.ENGLISH)
    with pytest.raises(PermissionDeniedError):
        service.get_profile(principal)


def test_profile_update_preserves_unspecified_nested_preferences_and_uses_version():
    _, repo, principal, service = build()
    service.initialize(principal, language=SupportedLanguage.ENGLISH)
    update_time = datetime(2026, 12, 7, 0, 0, 1, tzinfo=UTC)
    service = CitizenAccountService(repo, clock=lambda: update_time)
    service.update_profile(
        principal,
        ProfileUpdateRequest(expected_version=1, accessibility_preferences={"high_contrast": True}),
    )
    response = service.update_profile(
        principal,
        ProfileUpdateRequest(
            expected_version=2, accessibility_preferences={"voice_guidance": True}
        ),
    )
    assert response.accessibility_preferences.high_contrast
    assert response.accessibility_preferences.voice_guidance
    assert response.version == 3 and response.updated_at == update_time


def test_unicode_profile_updates_are_preserved():
    _, _, principal, service = build()
    service.initialize(principal, language=SupportedLanguage.ENGLISH)
    response = service.update_profile(
        principal, ProfileUpdateRequest(expected_version=1, preferred_display_name="தமிழ் නම")
    )
    assert response.preferred_display_name == "தமிழ் නම"


def test_profile_update_rejects_stale_version_and_keeps_original_record():
    store, _, principal, service = build()
    service.initialize(principal, language=SupportedLanguage.ENGLISH)
    with pytest.raises(ResourceConflictError):
        service.update_profile(
            principal,
            ProfileUpdateRequest(expected_version=9, preferred_display_name="Synthetic"),
        )
    profile = next(v for (c, _), v in store.values.items() if c == Collection.PROFILES)
    assert profile["preferred_display_name"] is None


def test_corrupt_or_incomplete_binding_fails_closed_without_recreation():
    store, _, principal, service = build()
    service.initialize(principal, language=SupportedLanguage.ENGLISH)
    original = dict(store.values)
    account_key = next(k for k in store.values if k[0] == Collection.ACCOUNTS)
    del store.values[account_key]
    corrupted = dict(store.values)
    with pytest.raises(ServiceUnavailableError):
        service.initialize(principal, language=SupportedLanguage.ENGLISH)
    assert store.values == corrupted
    assert original != corrupted


@pytest.mark.parametrize(
    "missing", [Collection.ACCOUNTS, Collection.PROFILES, Collection.ASSURANCE]
)
def test_missing_linked_record_fails_closed_without_reinitialization(missing):
    store, _, principal, service = build()
    service.initialize(principal, language=SupportedLanguage.ENGLISH)
    key = next(k for k in store.values if k[0] == missing)
    del store.values[key]
    before = dict(store.values)
    with pytest.raises(ServiceUnavailableError):
        service.initialize(principal, language=SupportedLanguage.ENGLISH)
    assert store.values == before


def test_missing_binding_is_not_automatically_created_by_ordinary_lookup():
    _, _, principal, service = build()
    with pytest.raises(ResourceNotFoundError):
        service.get_profile(principal)


def test_account_dependency_factories_are_lazy_and_profile_lookup_does_not_initialize():
    from app.shared.dependencies.accounts import (
        get_citizen_account_service,
        get_citizen_repository,
    )

    store = Store()
    provider = Provider(store)
    repository = get_citizen_repository(provider)
    service = get_citizen_account_service(repository)
    repository._runner = transact
    _, _, principal, _ = build()
    assert provider.calls == 0
    with pytest.raises(ResourceNotFoundError):
        service.get_profile(principal)
    assert provider.calls == 1
    assert store.values == {}


def test_independent_principal_cannot_read_or_update_another_accounts_profile():
    store, repo, principal_a, _ = build()
    principal_b = principal_a.model_copy(update={"firebase_uid": "synthetic-user-b"})
    service = CitizenAccountService(repo, clock=lambda: NOW)
    profile_a = service.initialize(principal_a, language=SupportedLanguage.SINHALA)
    service.initialize(principal_b, language=SupportedLanguage.ENGLISH)
    before = dict(store.values)
    assert service.get_profile(principal_a) == profile_a
    updated_a = service.update_profile(
        principal_a,
        ProfileUpdateRequest(expected_version=1, preferred_display_name="Synthetic A"),
    )
    assert updated_a.preferred_display_name == "Synthetic A"
    records_b = repo.get_self(principal_b.firebase_uid)
    assert records_b.profile.preferred_display_name is None
    assert records_b.profile.version == 1
    assert sum(c == Collection.ACCOUNTS for c, _ in store.values) == 2
    assert store.values != before


@pytest.mark.parametrize(
    "collection,field,value",
    [
        (Collection.BINDINGS, "firebase_uid", "different-synthetic-uid"),
        (Collection.ACCOUNTS, "citizen_id", str(uuid4())),
        (Collection.PROFILES, "citizen_id", str(uuid4())),
        (Collection.ASSURANCE, "citizen_id", str(uuid4())),
    ],
)
def test_binding_and_record_ownership_mismatches_fail_closed(collection, field, value):
    store, _, principal, service = build()
    service.initialize(principal, language=SupportedLanguage.ENGLISH)
    key, record = next((k, v) for k, v in store.values.items() if k[0] == collection)
    record[field] = value
    store.values[key] = record
    with pytest.raises(ServiceUnavailableError):
        service.get_profile(principal)


@pytest.mark.parametrize(
    "collection,field,value",
    [
        (Collection.ACCOUNTS, "schema_version", 77),
        (Collection.PROFILES, "schema_version", 77),
        (Collection.ASSURANCE, "schema_version", 77),
        (Collection.BINDINGS, "schema_version", 77),
        (Collection.PROFILES, "preferred_language", "unsupported"),
    ],
)
def test_unsupported_or_malformed_stored_data_fails_closed(collection, field, value):
    store, _, principal, service = build()
    service.initialize(principal, language=SupportedLanguage.ENGLISH)
    key, record = next((k, v) for k, v in store.values.items() if k[0] == collection)
    record[field] = value
    store.values[key] = record
    with pytest.raises(ServiceUnavailableError):
        service.get_profile(principal)


@pytest.mark.parametrize("status", ["suspended", "disabled", "deletion_requested", "deleted"])
def test_inactive_account_cannot_update_profile(status):
    store, _, principal, service = build()
    service.initialize(principal, language=SupportedLanguage.ENGLISH)
    key, account = next((k, v) for k, v in store.values.items() if k[0] == Collection.ACCOUNTS)
    account["status"] = status
    if status in {"deletion_requested", "deleted"}:
        account["deletion_request_id"] = str(uuid4())
        account["deletion_requested_at"] = NOW
        if status == "deleted":
            account["deletion_completed_at"] = NOW
    store.values[key] = account
    original_profile = next(
        v.copy() for (c, _), v in store.values.items() if c == Collection.PROFILES
    )
    with pytest.raises(PermissionDeniedError):
        service.update_profile(
            principal,
            ProfileUpdateRequest(expected_version=1, preferred_display_name="Synthetic"),
        )
    profile = next(v for (c, _), v in store.values.items() if c == Collection.PROFILES)
    assert profile == original_profile


def test_profile_update_concurrency_allows_one_version_one_writer():
    store, repo, principal, _ = build()
    base_service = CitizenAccountService(repo, clock=lambda: NOW)
    base_service.initialize(principal, language=SupportedLanguage.ENGLISH)
    barrier = Barrier(2)

    def contending_runner(client, callback):
        first = True
        for _ in range(5):
            tx = client.transaction()
            result = callback(tx)
            if first:
                first = False
                barrier.wait(timeout=3)
            try:
                tx.commit()
                return result
            except db_errors.Aborted:
                continue
        raise db_errors.RetryError(
            "profile retry exhaustion marker", db_errors.Aborted("contention marker")
        )

    contended = FirestoreCitizenRepository(Provider(store), runner=contending_runner)
    service = CitizenAccountService(contended, clock=lambda: NOW)
    outcomes = []

    def update(name):
        try:
            outcomes.append(
                service.update_profile(
                    principal,
                    ProfileUpdateRequest(expected_version=1, preferred_display_name=name),
                )
            )
        except ResourceConflictError as error:
            outcomes.append(error)

    threads = [Thread(target=update, args=(name,)) for name in ("Synthetic A", "Synthetic B")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=5)
    assert not any(thread.is_alive() for thread in threads)
    assert sum(isinstance(item, ResourceConflictError) for item in outcomes) == 1
    assert sum(not isinstance(item, ResourceConflictError) for item in outcomes) == 1
    profile = next(v for (c, _), v in store.values.items() if c == Collection.PROFILES)
    assert profile["version"] == 2
    assert profile["preferred_display_name"] in {"Synthetic A", "Synthetic B"}


@pytest.mark.parametrize(
    "error",
    [
        db_errors.DeadlineExceeded("secret-sdk-marker"),
        db_errors.PermissionDenied("secret-sdk-marker"),
        db_errors.ServiceUnavailable("secret-sdk-marker"),
    ],
)
def test_firestore_availability_and_permission_failures_are_sanitized(error, caplog):
    store = Store()
    store.read_error = error
    repository = FirestoreCitizenRepository(Provider(store))
    with pytest.raises(ServiceUnavailableError) as raised:
        repository.get_binding(UID)
    assert "secret-sdk-marker" not in str(raised.value)
    assert UID not in str(raised.value)
    assert caplog.text == ""


def test_not_found_and_retry_exhaustion_have_safe_domain_errors():
    store = Store()
    store.read_error = db_errors.NotFound("private document path marker")
    repository = FirestoreCitizenRepository(Provider(store))
    with pytest.raises(ResourceNotFoundError) as not_found:
        repository.get_binding(UID)
    assert "private document path marker" not in str(not_found.value)

    def exhausted(_client, _callback):
        raise db_errors.RetryError("private retry detail", db_errors.Aborted("private cause"))

    repository = FirestoreCitizenRepository(Provider(Store()), runner=exhausted)
    with pytest.raises(ServiceUnavailableError) as retry_error:
        repository.get_self(UID)
    assert "private retry detail" not in str(retry_error.value)


def test_unexpected_programming_errors_are_not_misclassified_as_database_outages():
    store = Store()
    store.read_error = ValueError("synthetic programming failure")
    repository = FirestoreCitizenRepository(Provider(store))
    with pytest.raises(ValueError, match="synthetic programming failure"):
        repository.get_binding(UID)


def test_profile_patch_rejects_privileged_fields_and_validation_failure_has_no_write():
    store, _, principal, service = build()
    service.initialize(principal, language=SupportedLanguage.ENGLISH)
    before = dict(store.values)
    for field, value in (
        ("citizen_id", str(uuid4())),
        ("firebase_uid", "attacker-controlled-uid"),
        ("status", "active"),
        ("permission_assignments", ["system_administrator"]),
        ("assurance", {"state": "authoritatively_verified"}),
        ("updated_at", NOW.isoformat()),
    ):
        with pytest.raises(ValidationError):
            ProfileUpdateRequest.model_validate(
                {"expected_version": 1, "preferred_display_name": "Synthetic", field: value}
            )
    assert store.values == before
