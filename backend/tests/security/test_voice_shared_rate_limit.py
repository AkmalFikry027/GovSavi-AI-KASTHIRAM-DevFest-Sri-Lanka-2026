"""Firestore voice quotas are shared by instances and fail closed."""

from types import SimpleNamespace

import pytest

from app.core.exceptions import RateLimitExceededError, ServiceUnavailableError
from app.modules.voice import shared_rate_limit


def test_firestore_transaction_rejects_sixth_call(monkeypatch: pytest.MonkeyPatch) -> None:
    from google.cloud import firestore

    monkeypatch.setattr(firestore, "transactional", lambda func: func)
    monkeypatch.setattr(shared_rate_limit, "time", lambda: 120.0)
    values = {}

    class Document:
        def get(self, *, transaction):  # type: ignore[no-untyped-def]
            return SimpleNamespace(exists=bool(values), to_dict=lambda: values)

    class Transaction:
        def set(self, document, payload):  # type: ignore[no-untyped-def]
            values.update(payload)

    class Client:
        def collection(self, name):  # type: ignore[no-untyped-def]
            assert name == "voice_rate_limits"
            return SimpleNamespace(document=lambda key: Document())

        def transaction(self):  # type: ignore[no-untyped-def]
            return Transaction()

    provider = SimpleNamespace(get_client=lambda: Client())
    for _ in range(5):
        shared_rate_limit._consume(provider, "synthetic-user")
    with pytest.raises(RateLimitExceededError):
        shared_rate_limit._consume(provider, "synthetic-user")


def test_firestore_unavailable_fails_closed() -> None:
    def unavailable():
        raise RuntimeError("internal store detail")

    provider = SimpleNamespace(get_client=unavailable)
    with pytest.raises(ServiceUnavailableError):
        shared_rate_limit._consume(provider, "synthetic-user")
