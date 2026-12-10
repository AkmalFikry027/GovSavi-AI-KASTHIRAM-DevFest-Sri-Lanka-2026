"""Shared quota coverage across limiter instances using Firestore Emulator."""

import asyncio
import os
from collections.abc import Generator
from hashlib import sha256
from typing import Any

import pytest

from app.core.config.settings import Settings
from app.core.exceptions import RateLimitExceededError
from app.core.security.rate_limiting import API_RATE_LIMIT_COLLECTION, ApiRateLimiter
from app.db.firestore import FirestoreClientProvider

pytestmark = pytest.mark.integration
PROJECT_ID = "demo-govsavi-step11"
FIRESTORE_HOST = "127.0.0.1:18180"


@pytest.fixture
def rate_limit_emulator() -> Generator[tuple[Settings, FirestoreClientProvider, Any], None, None]:
    if os.environ.get("GOVSAVI_RUN_FIREBASE_EMULATOR_TESTS") != "1":
        pytest.skip("Run scripts/test_firebase_emulators.sh for Firestore Emulator coverage")
    if (
        os.environ.get("GOOGLE_CLOUD_PROJECT") != PROJECT_ID
        or os.environ.get("FIRESTORE_EMULATOR_HOST") != FIRESTORE_HOST
    ):
        pytest.fail("Rate limit emulator tests require the fixed demo project and localhost")
    settings = Settings(
        _env_file=None,
        app_env="testing",
        firebase_project_id=PROJECT_ID,
        google_cloud_project=PROJECT_ID,
        firestore_emulator_host=FIRESTORE_HOST,
        api_rate_limit_backend="firestore",
        api_rate_limit_public_requests=1,
        api_rate_limit_public_burst=10,
    )
    provider = FirestoreClientProvider(settings)
    client = provider.get_client()
    try:
        yield settings, provider, client
    finally:
        provider.close()


def test_firestore_limits_are_shared_between_instances(rate_limit_emulator, monkeypatch):
    fixed_time = 1_800_000_000.0
    monkeypatch.setattr("app.core.security.rate_limiting.time", lambda: fixed_time)
    settings, provider, client = rate_limit_emulator
    first_instance = ApiRateLimiter(settings, provider)
    second_instance = ApiRateLimiter(settings, provider)
    policy = first_instance.policy("emulator-catalogue", "public")
    subject = "uid:synthetic-cross-instance"

    subject_hash = sha256(subject.encode()).hexdigest()
    document_ids = [
        sha256(key.encode()).hexdigest()
        for key, _limit, _lifetime in first_instance._buckets(subject_hash, policy, fixed_time)
    ]
    try:
        asyncio.run(first_instance.consume(subject, policy))
        with pytest.raises(RateLimitExceededError):
            asyncio.run(second_instance.consume(subject, policy))
    finally:
        for document_id in document_ids:
            client.collection(API_RATE_LIMIT_COLLECTION).document(document_id).delete()
