"""Test-only route integration for auth, server account resolution and authorization."""

import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from types import SimpleNamespace
from typing import Annotated
from uuid import uuid4

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from firebase_admin import auth

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError
from app.core.logging import configure_logging
from app.core.security.authorization import AuthorizationContext, Permission
from app.main import create_app
from app.modules.auth.service import FirebaseTokenVerifier
from app.modules.identity.models import IdentityAssurance
from app.modules.users.models import CitizenAccount, CitizenProfile, FirebaseUIDBinding
from app.modules.users.repository import AccountRecords
from app.shared.dependencies.accounts import get_citizen_repository
from app.shared.dependencies.authentication import get_token_verifier
from app.shared.dependencies.authorization import require_permission
from app.shared.schemas.domain import AccountRole, AccountStatus, SupportedLanguage
from tests.auth_fixtures import NOW, PROJECT, TOKEN, claims

SENSITIVE = "synthetic-authz-private-marker"


class Repository:
    def __init__(self):
        self.records = {}
        self.calls = []
        self.fail = None

    def get_self(self, uid):
        self.calls.append((uid, threading.get_ident()))
        if self.fail is not None:
            raise self.fail
        return self.records.get(uid)


def _records(uid):
    citizen_id = uuid4()
    created = NOW.replace(hour=0, minute=0, second=0, microsecond=0)
    account = CitizenAccount(
        citizen_id=citizen_id,
        status=AccountStatus.ACTIVE,
        permission_assignments=frozenset({AccountRole.CITIZEN}),
        created_at=created,
        updated_at=NOW,
    )
    profile = CitizenProfile(
        citizen_id=citizen_id,
        preferred_language=SupportedLanguage.ENGLISH,
        created_at=created,
        updated_at=NOW,
    )
    binding = FirebaseUIDBinding(firebase_uid=uid, citizen_id=citizen_id, created_at=created)
    assurance = IdentityAssurance(citizen_id=citizen_id, updated_at=NOW)
    return AccountRecords(binding, account, profile, assurance)


@pytest.fixture
def harness(monkeypatch):
    settings = Settings(_env_file=None, firebase_project_id=PROJECT)
    stream = StringIO()
    logger = configure_logging(settings, stream=stream, logger_name=f"govsavi.authz-test.{uuid4()}")
    monkeypatch.setattr("app.main.configure_logging", lambda *args, **kwargs: logger)
    application = create_app(settings)
    repository = Repository()
    monkeypatch.setattr(
        application.state.firebase_provider, "get_app", lambda: SimpleNamespace(project_id=PROJECT)
    )
    monkeypatch.setattr(auth, "verify_id_token", lambda *_args, **_kwargs: claims())
    application.dependency_overrides[get_token_verifier] = lambda: FirebaseTokenVerifier(
        application.state.firebase_provider, clock=lambda: NOW
    )
    application.dependency_overrides[get_citizen_repository] = lambda: repository

    @application.get("/test/public")
    async def public(
        context: Annotated[
            AuthorizationContext,
            Depends(require_permission(Permission.PUBLIC_SERVICE_DISCOVERY)),
        ],
    ):
        await asyncio.sleep(0)
        return {"actor": context.actor_type.value}

    @application.get("/test/initialize")
    async def initialize(
        context: Annotated[
            AuthorizationContext,
            Depends(require_permission(Permission.ACCOUNT_INITIALIZE)),
        ],
    ):
        await asyncio.sleep(0)
        return {"actor": context.actor_type.value}

    @application.get("/test/profile")
    async def profile(
        context: Annotated[
            AuthorizationContext,
            Depends(require_permission(Permission.PROFILE_READ_SELF)),
        ],
    ):
        await asyncio.sleep(0)
        return {"authorized": True, "endpoint_thread": threading.get_ident()}

    @application.get("/test/admin")
    async def admin(
        context: Annotated[
            AuthorizationContext,
            Depends(require_permission(Permission.ADMINISTRATOR_ACCESS)),
        ],
    ):
        return {"actor": context.actor_type.value}

    with TestClient(application, raise_server_exceptions=False) as client:
        yield client, repository, stream


def test_public_guest_and_missing_account_bootstrap_permissions(harness):
    client, repository, _ = harness
    guest = client.get("/test/public")
    assert guest.status_code == 200 and guest.json() == {"actor": "guest"}
    assert repository.calls == []

    absent = client.get("/test/profile")
    assert absent.status_code == 401
    assert client.get("/test/initialize").status_code == 401
    init = client.get("/test/initialize", headers={"Authorization": f"Bearer {TOKEN}"})
    assert init.status_code == 200 and init.json() == {"actor": "authenticated"}
    assert repository.calls[-1][0] == "synthetic-subject"
    assert repository.records == {}


def test_initialized_citizen_is_resolved_from_verified_uid_and_only_safe_result_returns(harness):
    client, repository, stream = harness
    repository.records["synthetic-subject"] = _records("synthetic-subject")
    response = client.get("/test/profile", headers={"Authorization": f"Bearer {TOKEN}"})
    assert response.status_code == 200
    assert response.json()["authorized"] is True
    assert "citizen_id" not in response.text and "synthetic-subject" not in response.text
    assert "synthetic-subject" not in stream.getvalue()


def test_async_route_dependency_resolves_synchronously_in_worker_thread(harness):
    client, repository, _ = harness
    repository.records["synthetic-subject"] = _records("synthetic-subject")
    response = client.get("/test/profile", headers={"Authorization": f"Bearer {TOKEN}"})
    assert response.status_code == 200
    assert repository.calls[-1][1] != response.json()["endpoint_thread"]


def test_custom_claims_do_not_grant_admin_and_forbidden_error_is_generic(harness, monkeypatch):
    client, repository, stream = harness
    repository.records["synthetic-subject"] = _records("synthetic-subject")
    monkeypatch.setattr(
        auth,
        "verify_id_token",
        lambda *_args, **_kwargs: (
            claims()
            | {
                "govsavi_role": "system_administrator",
                "admin": True,
                "roles": ["system_administrator"],
            }
        ),
    )
    response = client.get("/test/admin", headers={"Authorization": f"Bearer {TOKEN}"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "PERMISSION_DENIED"
    assert response.json()["request_id"] == response.headers["x-request-id"]
    assert "system_administrator" not in response.text
    assert "synthetic-subject" not in stream.getvalue()


def test_database_failure_fails_closed_with_request_id_and_no_sensitive_details(harness):
    client, repository, stream = harness
    repository.fail = ServiceUnavailableError(SENSITIVE)
    response = client.get("/test/profile", headers={"Authorization": f"Bearer {TOKEN}"})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert response.json()["request_id"] == response.headers["x-request-id"]
    assert SENSITIVE not in response.text and SENSITIVE not in stream.getvalue()


def test_concurrent_requests_keep_authorization_contexts_separate(harness, monkeypatch):
    client, repository, stream = harness
    uid_a, uid_b = "synthetic-principal-a", "synthetic-principal-b"
    repository.records[uid_a] = _records(uid_a)
    repository.records[uid_b] = _records(uid_b)
    monkeypatch.setattr(auth, "verify_id_token", lambda token, **_kwargs: claims(uid=token))

    def send(token):
        return client.get("/test/profile", headers={"Authorization": f"Bearer {token}"})

    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(executor.map(send, (uid_a, uid_b)))
    assert all(response.status_code == 200 for response in responses)
    assert len({response.headers["x-request-id"] for response in responses}) == 2
    assert uid_a not in stream.getvalue() and uid_b not in stream.getvalue()


def test_health_remains_public_and_does_not_resolve_authorization_context(harness):
    client, repository, _ = harness
    response = client.get("/api/v1/health", headers={"Authorization": "Bearer invalid"})
    assert response.status_code == 200
    assert repository.calls == []
