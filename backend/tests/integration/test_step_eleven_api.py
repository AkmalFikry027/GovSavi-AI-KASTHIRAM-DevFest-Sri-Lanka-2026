"""API contract tests use in-memory transactions and synthetic principals only."""

from datetime import timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.config.settings import Settings
from app.core.exceptions import AuthenticationRequiredError
from app.core.security.safety_policy import SafetyPolicy
from app.main import create_app
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.auth.service import utc_now
from app.modules.users.firestore_repository import FirestoreCitizenRepository
from app.modules.users.service import CitizenAccountService
from app.modules.verification.repository import FirestoreVerificationRepository
from app.modules.verification.service import SimulatedVerificationService
from app.shared.dependencies.accounts import (
    get_citizen_account_service,
    get_citizen_repository,
    get_simulated_verification_service,
    get_verification_repository,
)
from app.shared.dependencies.authentication import (
    get_session_revocation_service,
    get_token_verifier,
)
from tests.unit.test_citizen_repository import Provider, Store, transact


class FakeTokenVerifier:
    def __init__(self, principal):
        self.principal = principal

    def verify(self, token):
        if token != "synthetic-valid-token":
            raise AuthenticationRequiredError()
        return self.principal


class FakeSessionRevocationService:
    def __init__(self):
        self.calls = 0

    def revoke_all(self, principal):
        self.calls += 1
        assert principal.firebase_uid == "synthetic/firebase-user"


def _configured_api():
    now = utc_now()
    principal = AuthenticatedPrincipal(
        firebase_uid="synthetic/firebase-user",
        issued_at=now,
        auth_time=now,
        expires_at=now + timedelta(hours=1),
        sign_in_provider="password",
    )
    settings = Settings(
        _env_file=None,
        app_env="testing",
        firebase_project_id="demo-govsavi-api",
        google_cloud_project="demo-govsavi-api",
        demo_mode=True,
        demo_verification_event_retention_days=30,
        demo_verification_idempotency_retention_days=30,
        api_rate_limit_sensitive_burst=10,
    )
    store = Store()
    provider = Provider(store)
    repository = FirestoreCitizenRepository(provider, runner=transact, clock=lambda: now)
    verification_repository = FirestoreVerificationRepository(
        provider,
        runner=transact,
        clock=lambda: now,
        event_retention_period=timedelta(days=30),
        idempotency_retention_period=timedelta(days=30),
        app_env="testing",
        demo_mode=True,
    )
    account_service = CitizenAccountService(repository, clock=lambda: now)
    verification_service = SimulatedVerificationService(
        verification_repository,
        repository,
        SafetyPolicy(settings),
        clock=lambda: now,
    )
    revocation_service = FakeSessionRevocationService()
    application = create_app(settings)
    application.dependency_overrides[get_token_verifier] = lambda: FakeTokenVerifier(principal)
    application.dependency_overrides[get_citizen_repository] = lambda: repository
    application.dependency_overrides[get_citizen_account_service] = lambda: account_service
    application.dependency_overrides[get_verification_repository] = lambda: verification_repository
    application.dependency_overrides[get_simulated_verification_service] = lambda: (
        verification_service
    )
    application.dependency_overrides[get_session_revocation_service] = lambda: revocation_service
    return application, store, principal, revocation_service


def _auth_headers(token="synthetic-valid-token"):
    return {"Authorization": f"Bearer {token}"}


def test_account_initialize_profile_update_and_account_reads_are_safe_and_non_cacheable():
    application, _, _, _ = _configured_api()
    with TestClient(application) as client:
        first = client.post(
            "/api/v1/accounts/me",
            headers=_auth_headers(),
            json={
                "preferred_display_name": "සින්තටික් නම",
                "preferred_language": "si",
                "accessibility_preferences": {"voice_guidance": True},
            },
        )
        repeat = client.post(
            "/api/v1/accounts/me",
            headers=_auth_headers(),
            json={"preferred_language": "ta"},
        )
        read = client.get("/api/v1/accounts/me", headers=_auth_headers())
        updated = client.patch(
            "/api/v1/accounts/me/profile",
            headers=_auth_headers(),
            json={"expected_version": 1, "accessibility_preferences": {"high_contrast": True}},
        )

    assert first.status_code == 201
    assert first.json()["account_status"] == "active"
    assert first.json()["profile"]["preferred_language"] == "si"
    assert first.json()["profile"]["accessibility_preferences"]["voice_guidance"] is True
    assert repeat.status_code == 200
    assert repeat.json()["profile"]["preferred_language"] == "si"
    assert read.status_code == 200 and read.headers["cache-control"] == "no-store"
    assert "firebase_uid" not in read.text
    assert updated.status_code == 200
    assert updated.json()["accessibility_preferences"]["high_contrast"] is True
    assert updated.json()["accessibility_preferences"]["voice_guidance"] is True
    assert updated.headers["cache-control"] == "no-store"


def test_simulated_verification_and_assurance_projection_preserve_disclaimers():
    application, _, _, _ = _configured_api()
    with TestClient(application) as client:
        client.post("/api/v1/accounts/me", headers=_auth_headers(), json={})
        verified = client.post(
            "/api/v1/accounts/me/identity-assurance/simulations",
            headers=_auth_headers(),
            json={
                "operation_id": str(uuid4()),
                "scenario_id": "demo_success_v1",
                "confirm_simulation": True,
            },
        )
        assurance = client.get("/api/v1/accounts/me/identity-assurance", headers=_auth_headers())

    assert verified.status_code == 200
    assert verified.json()["is_simulated"] is True
    assert verified.json()["simulation_metadata"]["official_government_approval"] is False
    assert assurance.status_code == 200
    assert assurance.json()["currently_effective"] is True
    assert assurance.json()["assurance_level"] == 2
    assert assurance.headers["cache-control"] == "no-store"
    assert '"citizen_id":' not in assurance.text
    assert '"firebase_uid":' not in assurance.text
    assert "scenario_id" not in assurance.text


def test_deletion_request_is_idempotent_and_blocks_profile_mutation():
    application, store, _, _ = _configured_api()
    with TestClient(application) as client:
        client.post("/api/v1/accounts/me", headers=_auth_headers(), json={})
        requested = client.post(
            "/api/v1/accounts/me/deletion-requests",
            headers=_auth_headers(),
            json={"confirm_deletion": True},
        )
        repeated = client.post(
            "/api/v1/accounts/me/deletion-requests",
            headers=_auth_headers(),
            json={"confirm_deletion": True},
        )
        summary = client.get("/api/v1/accounts/me", headers=_auth_headers())
        blocked = client.patch(
            "/api/v1/accounts/me/profile",
            headers=_auth_headers(),
            json={"expected_version": 1, "preferred_language": "en"},
        )

    assert requested.status_code == 202
    assert requested.json() == repeated.json()
    assert summary.status_code == 200
    assert summary.json()["account_status"] == "deletion_requested"
    assert summary.json()["profile"] is None
    assert blocked.status_code == 403
    events = [
        value
        for (collection, _), value in store.values.items()
        if collection == "account_lifecycle_events"
    ]
    assert sum(event["to_state"] == "deletion_requested" for event in events) == 1


def test_session_revocation_returns_no_body_only_after_service_confirmation():
    application, _, _, service = _configured_api()
    with TestClient(application) as client:
        client.post("/api/v1/accounts/me", headers=_auth_headers(), json={})
        response = client.post(
            "/api/v1/auth/sessions/revoke",
            headers=_auth_headers(),
            json={"confirm_all_sessions": True},
        )

    assert response.status_code == 204
    assert response.content == b""
    assert response.headers["cache-control"] == "no-store"
    assert service.calls == 1


def test_invalid_credentials_and_sensitive_validation_values_are_not_reflected():
    application, _, _, _ = _configured_api()
    with TestClient(application) as client:
        missing = client.get("/api/v1/accounts/me")
        invalid = client.post(
            "/api/v1/accounts/me", headers=_auth_headers("bad-synthetic-token"), json={}
        )
        malformed = client.post(
            "/api/v1/accounts/me",
            headers=_auth_headers(),
            json={"firebase_uid": "synthetic-sensitive-uid-marker"},
        )

    assert missing.status_code == 401
    assert invalid.status_code == 401
    assert malformed.status_code == 422
    assert "synthetic-sensitive-uid-marker" not in malformed.text
    assert malformed.headers.get("x-request-id")
