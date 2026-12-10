"""Firestore transaction backed voice limit for multiple backend instances."""

import asyncio
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from time import time

from app.core.exceptions import RateLimitExceededError, ServiceUnavailableError
from app.db.firestore import FirestoreClientProvider


async def limit_voice_requests(provider: FirestoreClientProvider, firebase_uid: str) -> None:
    """Consume one of five calls in the current minute, failing closed on store errors."""
    await asyncio.to_thread(_consume, provider, firebase_uid)


def _consume(provider: FirestoreClientProvider, firebase_uid: str) -> None:
    try:
        from google.cloud import firestore

        client = provider.get_client()
        bucket = int(time() // 60)
        document_id = sha256(f"{firebase_uid}:{bucket}".encode()).hexdigest()
        document = client.collection("voice_rate_limits").document(document_id)
        transaction = client.transaction()

        @firestore.transactional
        def update(tx):  # type: ignore[no-untyped-def]
            snapshot = document.get(transaction=tx)
            count = int((snapshot.to_dict() or {}).get("count", 0)) if snapshot.exists else 0
            if count >= 5:
                raise RateLimitExceededError(retry_after_seconds=60)
            tx.set(
                document,
                {
                    "count": count + 1,
                    "expires_at": datetime.now(UTC) + timedelta(minutes=2),
                },
            )

        update(transaction)
    except RateLimitExceededError:
        raise
    except Exception:
        raise ServiceUnavailableError() from None
