"""Only verified minimal authentication fields survive claims projection."""

from types import SimpleNamespace
from unittest.mock import Mock

from firebase_admin import auth

from app.modules.auth.service import FirebaseTokenVerifier
from tests.auth_fixtures import NOW, PROJECT, TOKEN, claims


def test_principal_drops_personal_and_untrusted_authorization_claims(monkeypatch):
    data = claims() | {
        "password": "synthetic-password-marker",
        "refresh_token": "synthetic-refresh-marker",
    }
    monkeypatch.setattr(auth, "verify_id_token", lambda *args, **kwargs: data)
    provider = Mock()
    provider.get_app.return_value = SimpleNamespace(project_id=PROJECT)
    principal = FirebaseTokenVerifier(provider, clock=lambda: NOW).verify(TOKEN)
    assert set(principal.model_dump()) == {
        "firebase_uid",
        "issued_at",
        "expires_at",
        "auth_time",
        "sign_in_provider",
    }
    for value in (
        TOKEN,
        "synthetic-password-marker",
        "synthetic-refresh-marker",
        "synthetic@example.invalid",
        "synthetic-phone-marker",
        "system_administrator",
        "untrusted-internal-id",
        "authoritative",
    ):
        assert value not in principal.model_dump_json()
    data["uid"] = "changed-after-verification"
    assert principal.firebase_uid == "synthetic-subject"
