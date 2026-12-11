"""Assistant quotas bound callers and fail closed across backend instances."""

from types import SimpleNamespace

import pytest

from app.core.config import Settings
from app.core.exceptions import RateLimitExceededError, ServiceUnavailableError
from app.modules.assistant import usage_quota


def test_memory_quota_limits_subject_and_global_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(usage_quota, "time", lambda: 120.0)
    quota = usage_quota.AssistantUsageQuota(
        Settings(
            _env_file=None,
            ai_requests_per_minute=2,
            ai_global_requests_per_minute=3,
            ai_daily_request_budget=3,
        )
    )
    quota._consume_memory("uid:one")
    quota._consume_memory("uid:one")
    with pytest.raises(RateLimitExceededError):
        quota._consume_memory("uid:one")
    quota._consume_memory("uid:two")
    with pytest.raises(RateLimitExceededError):
        quota._consume_memory("uid:three")


def test_firestore_quota_is_atomic_and_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    from google.cloud import firestore

    monkeypatch.setattr(firestore, "transactional", lambda func: func)
    monkeypatch.setattr(usage_quota, "time", lambda: 120.0)
    values: dict[str, dict[str, object]] = {}

    class Document:
        def __init__(self, key: str) -> None:
            self.key = key

        def get(self, *, transaction):  # type: ignore[no-untyped-def]
            content = values.get(self.key)
            return SimpleNamespace(exists=content is not None, to_dict=lambda: content)

    class Transaction:
        def set(self, document, payload):  # type: ignore[no-untyped-def]
            values[document.key] = payload

    class Client:
        def collection(self, name):  # type: ignore[no-untyped-def]
            assert name == "assistant_usage_quota"
            return SimpleNamespace(document=lambda key: Document(key))

        def transaction(self):  # type: ignore[no-untyped-def]
            return Transaction()

    quota = usage_quota.AssistantUsageQuota(
        Settings(_env_file=None, ai_rate_limit_backend="firestore", ai_requests_per_minute=2)
    )
    provider = SimpleNamespace(get_client=lambda: Client())
    quota._consume_firestore(provider, "uid:synthetic")
    quota._consume_firestore(provider, "uid:synthetic")
    with pytest.raises(RateLimitExceededError):
        quota._consume_firestore(provider, "uid:synthetic")
    assert all("synthetic" not in key for key in values)
    assert all("expires_at" in value for value in values.values())

    unavailable = SimpleNamespace(get_client=lambda: (_ for _ in ()).throw(RuntimeError()))
    with pytest.raises(ServiceUnavailableError):
        quota._consume_firestore(unavailable, "uid:synthetic")
