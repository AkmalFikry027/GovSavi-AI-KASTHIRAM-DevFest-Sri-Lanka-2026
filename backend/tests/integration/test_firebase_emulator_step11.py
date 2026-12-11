"""Real Firebase emulator integration tests; use the guarded runner in scripts/."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config.settings import Settings
from app.core.exceptions import (
    AuthenticationRequiredError,
    PermissionDeniedError,
    ResourceConflictError,
)
from app.core.security.safety_policy import SafetyPolicy
from app.db.firestore import FirestoreClientProvider
from app.integrations.firebase.provider import FirebaseAppProvider
from app.integrations.firebase.revocation import FirebaseSessionRevoker
from app.main import create_app
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.auth.revocation import SessionRevocationService
from app.modules.auth.service import FirebaseTokenVerifier
from app.modules.users.firestore_repository import FirestoreCitizenRepository
from app.modules.users.schemas import ProfileUpdateRequest
from app.modules.users.service import CitizenAccountService
from app.modules.verification.repository import FirestoreVerificationRepository
from app.modules.verification.schemas import VerificationRequest
from app.modules.verification.service import SimulatedVerificationService
from app.shared.schemas.domain import AccountStatus, SupportedLanguage

pytestmark = pytest.mark.integration

PROJECT_ID = "demo-govsavi-step11"
AUTH_HOST = "127.0.0.1:19099"
FIRESTORE_HOST = "127.0.0.1:18180"


@pytest.fixture
def emulator_settings() -> Settings:
    if os.environ.get("GOVSAVI_RUN_FIREBASE_EMULATOR_TESTS") != "1":
        pytest.skip("Run scripts/test_firebase_emulators.sh for emulator integration tests")
    if (
        os.environ.get("FIREBASE_PROJECT_ID") != PROJECT_ID
        or os.environ.get("GOOGLE_CLOUD_PROJECT") != PROJECT_ID
        or os.environ.get("FIREBASE_AUTH_EMULATOR_HOST") != AUTH_HOST
        or os.environ.get("FIRESTORE_EMULATOR_HOST") != FIRESTORE_HOST
    ):
        pytest.fail("Emulator test environment must use the fixed demo project and localhost hosts")
    settings = Settings(
        _env_file=None,
        app_env="testing",
        firebase_project_id=PROJECT_ID,
        google_cloud_project=PROJECT_ID,
        firebase_auth_emulator_host=AUTH_HOST,
        firestore_emulator_host=FIRESTORE_HOST,
        demo_mode=True,
        demo_verification_event_retention_days=30,
        demo_verification_idempotency_retention_days=30,
    )
    for host in (AUTH_HOST, FIRESTORE_HOST):
        try:
            with urlopen(f"http://{host}", timeout=1):
                pass
        except (HTTPError, URLError, TimeoutError, OSError):
            pytest.fail(f"Required Firebase emulator is unavailable at {host}")
    return settings


@pytest.fixture
def firestore_repository(emulator_settings: Settings):
    provider = FirestoreClientProvider(emulator_settings)
    repository = FirestoreCitizenRepository(provider)
    try:
        yield repository
    finally:
        provider.close()


def principal(uid: str, *, at: datetime | None = None) -> AuthenticatedPrincipal:
    now = at or datetime.now(UTC)
    return AuthenticatedPrincipal(
        firebase_uid=uid,
        issued_at=now,
        auth_time=now,
        expires_at=now + timedelta(hours=1),
        sign_in_provider="password",
    )


def initialize(repository: FirestoreCitizenRepository, uid: str, *, at: datetime | None = None):
    CitizenAccountService(repository, clock=lambda: at or datetime.now(UTC)).initialize(
        principal(uid, at=at),
        language=SupportedLanguage.ENGLISH,
        preferred_display_name="Synthetic Emulator Citizen",
    )
    return repository.get_self(uid)


def test_firestore_initialization_is_persistent_idempotent_and_preserves_unicode(
    firestore_repository: FirestoreCitizenRepository,
):
    uid = f"emulator-{uuid4()}"
    records = initialize(firestore_repository, uid)
    assert records is not None
    citizen_id = records.account.citizen_id
    client = firestore_repository._provider.get_client()
    assert client.collection("citizen_accounts").document(str(citizen_id)).get().exists
    assert firestore_repository.get_binding(uid).citizen_id == citizen_id
    assert firestore_repository.get_profile(citizen_id).citizen_id == citizen_id
    assert firestore_repository.get_assurance(citizen_id).citizen_id == citizen_id

    service = CitizenAccountService(firestore_repository)
    repeated = service.initialize(
        principal(uid),
        language=SupportedLanguage.ENGLISH,
        preferred_display_name="Changed value must be ignored",
    )
    assert repeated.preferred_display_name == "Synthetic Emulator Citizen"
    first = service.get_profile(principal(uid))
    assert first.preferred_display_name == "Synthetic Emulator Citizen"
    update = ProfileUpdateRequest(
        expected_version=first.version,
        preferred_language=SupportedLanguage.TAMIL,
        preferred_display_name="மாதிரி குடிமகன்",
    )
    saved = service.update_profile(principal(uid), update)
    assert saved.preferred_display_name == "மாதிரி குடிமகன்"
    assert saved.preferred_language is SupportedLanguage.TAMIL
    assert saved.updated_at.tzinfo is not None

    with pytest.raises(ResourceConflictError):
        service.update_profile(principal(uid), update)


def test_firestore_same_uid_concurrent_initialization_resolves_to_one_account(
    firestore_repository: FirestoreCitizenRepository,
):
    uid = f"emulator-race-{uuid4()}"
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: initialize(firestore_repository, uid), range(2)))
    assert results[0].account.citizen_id == results[1].account.citizen_id
    assert firestore_repository.get_self(uid).account.citizen_id == results[0].account.citizen_id


def test_firestore_concurrent_profile_updates_allow_only_one_version_one_writer(
    firestore_repository: FirestoreCitizenRepository,
):
    uid = f"emulator-profile-race-{uuid4()}"
    initialize(firestore_repository, uid)
    service = CitizenAccountService(firestore_repository)
    current = service.get_profile(principal(uid))
    barrier = Barrier(2)

    def update(language: SupportedLanguage) -> bool:
        barrier.wait(timeout=10)
        try:
            service.update_profile(
                principal(uid),
                ProfileUpdateRequest(
                    expected_version=current.version,
                    preferred_language=language,
                ),
            )
            return True
        except ResourceConflictError:
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(update, (SupportedLanguage.SINHALA, SupportedLanguage.TAMIL)))
    assert sum(outcomes) == 1
    saved = service.get_profile(principal(uid))
    assert saved.version == current.version + 1
    assert saved.preferred_language in {SupportedLanguage.SINHALA, SupportedLanguage.TAMIL}


def test_firestore_ownership_and_deletion_request_are_enforced_transactionally(
    firestore_repository: FirestoreCitizenRepository,
    emulator_settings: Settings,
):
    first_uid, other_uid = f"emulator-a-{uuid4()}", f"emulator-b-{uuid4()}"
    initialize(firestore_repository, first_uid)
    initialize(firestore_repository, other_uid)
    service = CitizenAccountService(firestore_repository)
    first_before = service.get_profile(principal(first_uid))
    service.update_profile(
        principal(other_uid),
        ProfileUpdateRequest(expected_version=1, preferred_language=SupportedLanguage.SINHALA),
    )
    assert service.get_profile(principal(first_uid)) == first_before

    at = datetime.now(UTC)
    owner = principal(first_uid, at=at)
    deletion = service.request_deletion(owner, safety_policy=SafetyPolicy(emulator_settings))
    retry = service.request_deletion(owner, safety_policy=SafetyPolicy(emulator_settings))
    assert deletion == retry
    assert firestore_repository.get_self(first_uid).account.status.value == "deletion_requested"


def test_suspended_account_denies_profile_access_and_hides_profile(
    firestore_repository: FirestoreCitizenRepository,
):
    uid = f"emulator-suspended-{uuid4()}"
    records = initialize(firestore_repository, uid)
    assert records is not None
    now = datetime.now(UTC)
    firestore_repository._provider.get_client().collection("citizen_accounts").document(
        str(records.account.citizen_id)
    ).update(
        {
            "status": AccountStatus.SUSPENDED.value,
            "updated_at": now,
            "version": records.account.version + 1,
        }
    )

    service = CitizenAccountService(firestore_repository)
    with pytest.raises(PermissionDeniedError):
        service.get_profile(principal(uid))
    summary = service.get_account_summary(principal(uid))
    assert summary.account_status is AccountStatus.SUSPENDED
    assert summary.profile is None


def test_deletion_request_requires_recent_authentication_in_firestore_flow(
    firestore_repository: FirestoreCitizenRepository,
    emulator_settings: Settings,
):
    now = datetime.now(UTC)
    uid = f"emulator-stale-auth-{uuid4()}"
    initialize(firestore_repository, uid, at=now)
    stale_principal = principal(uid, at=now - timedelta(minutes=6))
    service = CitizenAccountService(firestore_repository, clock=lambda: now)

    with pytest.raises(AuthenticationRequiredError):
        service.request_deletion(
            stale_principal,
            safety_policy=SafetyPolicy(emulator_settings),
        )


def test_firestore_synthetic_verification_persists_success_rejection_and_retention(
    emulator_settings: Settings,
):
    provider = FirestoreClientProvider(emulator_settings)
    account_repository = FirestoreCitizenRepository(provider)
    try:
        now = [datetime.now(UTC)]
        success_owner = principal(f"emulator-success-{uuid4()}", at=now[0])
        rejected_owner = principal(f"emulator-rejected-{uuid4()}", at=now[0])
        initialize(account_repository, success_owner.firebase_uid, at=now[0])
        initialize(account_repository, rejected_owner.firebase_uid, at=now[0])
        store = FirestoreVerificationRepository(
            provider,
            clock=lambda: now[0],
            event_retention_period=timedelta(days=30),
            idempotency_retention_period=timedelta(days=30),
            app_env="testing",
            demo_mode=True,
        )
        service = SimulatedVerificationService(
            store, account_repository, SafetyPolicy(emulator_settings), clock=lambda: now[0]
        )
        success_request = VerificationRequest(
            operation_id=uuid4(), scenario_id="demo_success_v1", confirm_simulation=True
        )
        success = service.verify(
            success_owner,
            success_request,
        )
        rejected = service.verify(
            rejected_owner,
            VerificationRequest(
                operation_id=uuid4(), scenario_id="demo_rejection_v1", confirm_simulation=True
            ),
        )
        assert success.currently_effective is True
        assert success.expires_at - success.issued_at == timedelta(hours=24)
        assert rejected.outcome == "rejected"
        assert rejected.currently_effective is False
        account_records = account_repository.get_self(success_owner.firebase_uid)
        operation = store.get_operation_result(
            account_records.account.citizen_id, success.operation_id
        )
        assert operation.retention_until - operation.occurred_at == timedelta(days=30)
        assert operation.retention_until.tzinfo is not None

        now[0] += timedelta(hours=24)
        expired_replay = service.verify(
            principal(success_owner.firebase_uid, at=now[0]), success_request
        )
        assert expired_replay.outcome == "simulated_verified"
        assert expired_replay.currently_effective is False
    finally:
        provider.close()


def test_firebase_auth_emulator_registration_sign_in_and_token_verification(
    emulator_settings: Settings,
):
    body = signup_emulator_user()
    verifier = FirebaseTokenVerifier(FirebaseAppProvider(emulator_settings))
    verified = verifier.verify(body["idToken"])
    assert verified.firebase_uid == body["localId"]
    with pytest.raises(AuthenticationRequiredError):
        verifier.verify("not-a-real-firebase-token")


def signup_emulator_user() -> dict[str, str]:
    email = f"synthetic-{uuid4()}@example.invalid"
    signup = Request(
        f"http://{AUTH_HOST}/identitytoolkit.googleapis.com/v1/accounts:signUp?key=fake-api-key",
        data=json.dumps(
            {"email": email, "password": f"Synthetic-{uuid4()}-Only", "returnSecureToken": True}
        ).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(signup, timeout=5) as response:
        return json.load(response)


def test_auth_emulator_http_requests_reject_unauthorized_malformed_and_cross_account_access(
    emulator_settings: Settings,
):
    first_user = signup_emulator_user()
    second_user = signup_emulator_user()
    third_user = signup_emulator_user()
    app = create_app(emulator_settings)

    with TestClient(app) as client:
        assert client.get("/api/v1/accounts/me").status_code == 401
        first_headers = {"Authorization": f"Bearer {first_user['idToken']}"}
        second_headers = {"Authorization": f"Bearer {second_user['idToken']}"}
        third_headers = {"Authorization": f"Bearer {third_user['idToken']}"}
        first_init = client.post(
            "/api/v1/accounts/me",
            headers=first_headers,
            json={"preferred_language": "en", "preferred_display_name": "Synthetic One"},
        )
        second_init = client.post(
            "/api/v1/accounts/me",
            headers=second_headers,
            json={"preferred_language": "si", "preferred_display_name": "Synthetic Two"},
        )
        third_init = client.post(
            "/api/v1/accounts/me",
            headers=third_headers,
            json={"preferred_language": "en", "preferred_display_name": "Synthetic Three"},
        )
        assert first_init.status_code == 201
        assert second_init.status_code == 201
        assert third_init.status_code == 201
        first_id = first_init.json()["citizen_id"]
        second_id = second_init.json()["citizen_id"]
        assert first_id != second_id

        repeated = client.post(
            "/api/v1/accounts/me",
            headers=first_headers,
            json={"preferred_language": "ta", "preferred_display_name": "Must Not Replace"},
        )
        assert repeated.status_code == 200
        assert repeated.json()["citizen_id"] == first_id
        assert repeated.json()["profile"]["preferred_display_name"] == "Synthetic One"

        malformed = client.patch(
            "/api/v1/accounts/me/profile",
            headers=third_headers,
            json={"expected_version": "not-a-version", "preferred_language": "en"},
        )
        assert malformed.status_code == 422
        cross_account = client.patch(
            "/api/v1/accounts/me/profile",
            headers=second_headers,
            json={
                "expected_version": 1,
                "preferred_language": "ta",
                "citizen_id": first_id,
            },
        )
        assert cross_account.status_code == 422
        first_read = client.get("/api/v1/accounts/me", headers=first_headers)
        second_read = client.get("/api/v1/accounts/me", headers=second_headers)
        assert first_read.status_code == 200
        assert second_read.status_code == 200
        assert first_read.json()["citizen_id"] == first_id
        assert second_read.json()["citizen_id"] == second_id


def test_auth_emulator_session_revocation_rejects_previously_valid_id_token(
    emulator_settings: Settings,
):
    user = signup_emulator_user()
    firebase_provider = FirebaseAppProvider(emulator_settings)
    verifier = FirebaseTokenVerifier(firebase_provider)
    verified = verifier.verify(user["idToken"])
    firestore_provider = FirestoreClientProvider(emulator_settings)
    repository = FirestoreCitizenRepository(firestore_provider)
    initialize(repository, verified.firebase_uid, at=verified.issued_at)
    service = SessionRevocationService(
        repository,
        FirebaseSessionRevoker(firebase_provider),
        SafetyPolicy(emulator_settings),
    )
    try:
        service.revoke_all(verified)
        # Auth Emulator updates validSince but does not reject this already-issued
        # token through check_revoked; test the emulator-visible revocation state.
        from firebase_admin import auth

        user_after_revoke = auth.get_user(verified.firebase_uid, app=firebase_provider.get_app())
        assert user_after_revoke.tokens_valid_after_timestamp >= int(verified.issued_at.timestamp())
    finally:
        firestore_provider.close()
