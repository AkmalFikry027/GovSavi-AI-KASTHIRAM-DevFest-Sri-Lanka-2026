from datetime import timedelta

import pytest
from firebase_admin.exceptions import FirebaseError

from app.core.config.settings import Settings
from app.core.exceptions import AuthenticationRequiredError, ServiceUnavailableError
from app.core.security.safety_policy import SafetyPolicy
from app.integrations.firebase.revocation import FirebaseSessionRevoker
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.auth.revocation import SessionRevocationService
from tests.unit.test_citizen_repository import NOW, Provider, build, transact


class FakeFirebaseApp:
    project_id = "demo-govsavi-session"


class FakeFirebaseProvider:
    def get_app(self):
        return FakeFirebaseApp()


def test_session_revocation_uses_only_server_resolved_uid_after_authorization():
    store, _, principal, account_service = build()
    account_service.initialize(principal, language="en")
    seen = []
    revoker = FirebaseSessionRevoker(
        FakeFirebaseProvider(), revoke=lambda uid, _app: seen.append(uid)
    )
    repository = build_repository(store)
    service = SessionRevocationService(
        repository,
        revoker,
        SafetyPolicy(Settings(_env_file=None, demo_mode=True)),
        clock=lambda: NOW,
    )
    service.revoke_all(principal)
    assert seen == [principal.firebase_uid]


def test_stale_authentication_denies_before_firebase_revocation():
    store, _, principal, account_service = build()
    account_service.initialize(principal, language="en")
    seen = []
    revoker = FirebaseSessionRevoker(
        FakeFirebaseProvider(), revoke=lambda uid, _app: seen.append(uid)
    )
    repository = build_repository(store)
    service = SessionRevocationService(
        repository,
        revoker,
        SafetyPolicy(Settings(_env_file=None, demo_mode=True)),
        clock=lambda: NOW,
    )
    stale = AuthenticatedPrincipal(
        firebase_uid=principal.firebase_uid,
        issued_at=NOW,
        auth_time=NOW - timedelta(minutes=5, microseconds=1),
        expires_at=NOW + timedelta(hours=1),
        sign_in_provider="password",
    )
    with pytest.raises(AuthenticationRequiredError):
        service.revoke_all(stale)
    assert seen == []


def test_firebase_revocation_failures_are_sanitized_but_programming_errors_propagate():
    failing = FirebaseSessionRevoker(
        FakeFirebaseProvider(),
        revoke=lambda _uid, _app: (_ for _ in ()).throw(
            FirebaseError("internal", "private sdk detail")
        ),
    )
    with pytest.raises(ServiceUnavailableError) as raised:
        failing.revoke_all("synthetic/firebase-user")
    assert "private sdk detail" not in str(raised.value)

    broken = FirebaseSessionRevoker(
        FakeFirebaseProvider(),
        revoke=lambda _uid, _app: (_ for _ in ()).throw(ValueError("synthetic programming error")),
    )
    with pytest.raises(ValueError, match="synthetic programming error"):
        broken.revoke_all("synthetic/firebase-user")


def build_repository(store):
    from app.modules.users.firestore_repository import FirestoreCitizenRepository

    return FirestoreCitizenRepository(Provider(store), runner=transact, clock=lambda: NOW)
