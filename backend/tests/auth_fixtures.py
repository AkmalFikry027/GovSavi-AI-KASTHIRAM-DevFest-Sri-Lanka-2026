"""Shared synthetic claims for mocked SDK-boundary tests; never real ID tokens."""

from datetime import UTC, datetime

NOW = datetime(2026, 12, 7, 1, 0, tzinfo=UTC)
PROJECT = "demo-govsavi-auth"
TOKEN = "synthetic-token-marker"
SENSITIVE = "synthetic-sensitive-sdk-message"


def claims(uid="synthetic-subject"):
    return {
        "uid": uid,
        "sub": uid,
        "aud": PROJECT,
        "iss": f"https://securetoken.google.com/{PROJECT}",
        "iat": int(NOW.timestamp()),
        "exp": int(NOW.timestamp()) + 3600,
        "auth_time": int(NOW.timestamp()),
        "firebase": {"sign_in_provider": "password"},
        "email": "synthetic@example.invalid",
        "phone_number": "synthetic-phone-marker",
        "roles": ["system_administrator"],
        "citizen_id": "untrusted-internal-id",
        "identity_assurance": "authoritative",
    }
