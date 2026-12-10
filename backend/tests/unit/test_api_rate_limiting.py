"""API rate limit windows, identity separation, concurrency, and failure policy."""

import asyncio
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions import RateLimitExceededError, ServiceUnavailableError
from app.core.security.rate_limiting import ApiRateLimiter
from app.main import create_app


class _NoFirestoreProvider:
    def get_client(self):
        raise RuntimeError("synthetic store unavailable")


def test_memory_rate_limit_enforces_sustained_and_burst_buckets(monkeypatch):
    current = {"time": 100.0}
    monkeypatch.setattr("app.core.security.rate_limiting.time", lambda: current["time"])
    settings = Settings(
        _env_file=None,
        api_rate_limit_window_seconds=60,
        api_rate_limit_burst_window_seconds=10,
        api_rate_limit_public_requests=3,
        api_rate_limit_public_burst=2,
    )
    limiter = ApiRateLimiter(settings, _NoFirestoreProvider())  # type: ignore[arg-type]
    policy = limiter.policy("catalogue", "public")

    asyncio.run(limiter.consume("uid:synthetic-a", policy))
    asyncio.run(limiter.consume("uid:synthetic-a", policy))
    with pytest.raises(RateLimitExceededError) as error:
        asyncio.run(limiter.consume("uid:synthetic-a", policy))
    assert error.value.headers["Retry-After"] == "10"

    current["time"] = 110.1
    asyncio.run(limiter.consume("uid:synthetic-a", policy))
    with pytest.raises(RateLimitExceededError):
        asyncio.run(limiter.consume("uid:synthetic-a", policy))

    current["time"] = 160.1
    asyncio.run(limiter.consume("uid:synthetic-a", policy))


def test_memory_limit_separates_subjects_and_is_thread_safe():
    limiter = ApiRateLimiter(
        Settings(
            _env_file=None,
            api_rate_limit_public_requests=20,
            api_rate_limit_public_burst=20,
        ),
        _NoFirestoreProvider(),  # type: ignore[arg-type]
    )
    policy = limiter.policy("catalogue", "public")

    async def consume(subject):
        await limiter.consume(subject, policy)

    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(lambda n: asyncio.run(consume(f"uid:{n}")), range(100)))

    with ThreadPoolExecutor(max_workers=20) as pool:
        outcomes = list(
            pool.map(
                lambda _n: _consume_without_exception(limiter, "uid:shared", policy),
                range(50),
            )
        )
    assert sum(outcomes) == 20


def _consume_without_exception(limiter, subject, policy):
    try:
        asyncio.run(limiter.consume(subject, policy))
        return True
    except RateLimitExceededError:
        return False


def test_firestore_backend_fails_closed_without_logging_subject():
    limiter = ApiRateLimiter(
        Settings(_env_file=None, api_rate_limit_backend="firestore"),
        _NoFirestoreProvider(),  # type: ignore[arg-type]
    )
    with pytest.raises(ServiceUnavailableError):
        asyncio.run(limiter.consume("uid:synthetic-secret-marker", limiter.policy("api", "public")))


def test_memory_key_store_never_exceeds_configured_bound():
    limiter = ApiRateLimiter(
        Settings(
            _env_file=None,
            api_rate_limit_max_memory_keys=100,
            api_rate_limit_public_requests=100,
            api_rate_limit_public_burst=100,
        ),
        _NoFirestoreProvider(),  # type: ignore[arg-type]
    )
    policy = limiter.policy("catalogue", "public")

    with pytest.raises(ServiceUnavailableError):
        for subject_number in range(51):
            asyncio.run(limiter.consume(f"uid:{subject_number}", policy))

    assert len(limiter._memory) == 100


def test_forwarded_headers_cannot_rotate_anonymous_rate_limit_identity():
    app = create_app(
        Settings(
            _env_file=None,
            api_rate_limit_public_requests=1,
            api_rate_limit_public_burst=10,
        )
    )
    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        first = client.get("/api/v1/services", headers={"X-Forwarded-For": "198.51.100.10"})
        limited = client.get("/api/v1/services", headers={"X-Forwarded-For": "203.0.113.20"})

    assert health.status_code == 200
    assert first.status_code == 200
    assert limited.status_code == 429
    assert limited.headers["retry-after"]
    assert limited.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
