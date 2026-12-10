"""Lazy opt-in sync dependencies; future routes must keep SDK work off the event loop."""

from datetime import timedelta
from typing import Annotated

from fastapi import Depends

from app.core.config.settings import Settings, get_settings
from app.core.security.safety_policy import SafetyPolicy, get_safety_policy
from app.db.firestore import FirestoreClientProvider, get_firestore_provider
from app.modules.users.firestore_repository import FirestoreCitizenRepository
from app.modules.users.service import CitizenAccountService
from app.modules.verification.repository import FirestoreVerificationRepository
from app.modules.verification.service import SimulatedVerificationService


def get_citizen_repository(
    provider: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
) -> FirestoreCitizenRepository:
    return FirestoreCitizenRepository(provider)


def get_citizen_account_service(
    repository: Annotated[FirestoreCitizenRepository, Depends(get_citizen_repository)],
) -> CitizenAccountService:
    return CitizenAccountService(repository)


def get_verification_repository(
    provider: Annotated[FirestoreClientProvider, Depends(get_firestore_provider)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> FirestoreVerificationRepository:
    enabled = (
        settings.app_env in {"development", "testing"}
        and settings.demo_mode
        and settings.demo_verification_event_retention_days == 30
        and settings.demo_verification_idempotency_retention_days == 30
    )
    return FirestoreVerificationRepository(
        provider,
        event_retention_period=timedelta(days=30) if enabled else None,
        idempotency_retention_period=timedelta(days=30) if enabled else None,
        app_env=settings.app_env,
        demo_mode=settings.demo_mode,
    )


def get_simulated_verification_service(
    verification_repository: Annotated[
        FirestoreVerificationRepository, Depends(get_verification_repository)
    ],
    account_repository: Annotated[FirestoreCitizenRepository, Depends(get_citizen_repository)],
    safety_policy: Annotated[SafetyPolicy, Depends(get_safety_policy)],
) -> SimulatedVerificationService:
    return SimulatedVerificationService(verification_repository, account_repository, safety_policy)
