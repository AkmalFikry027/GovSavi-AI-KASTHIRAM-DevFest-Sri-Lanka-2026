from datetime import timedelta

import pytest

from app.core.config.settings import Settings
from app.shared.dependencies.accounts import get_verification_repository
from tests.unit.test_citizen_repository import Provider, Store


def test_approved_prototype_retention_configuration_is_exactly_thirty_days():
    settings = Settings(
        _env_file=None,
        app_env="testing",
        demo_verification_event_retention_days=30,
        demo_verification_idempotency_retention_days=30,
    )
    assert settings.demo_verification_event_retention_days == 30
    assert settings.demo_verification_idempotency_retention_days == 30


@pytest.mark.parametrize("days", [0, -1, 1, 29, 31, 365])
def test_invalid_or_unapproved_retention_values_are_rejected(days):
    with pytest.raises(ValueError):
        Settings(
            _env_file=None,
            app_env="testing",
            demo_verification_event_retention_days=days,
            demo_verification_idempotency_retention_days=30,
        )


def test_missing_retention_configuration_disables_dependency_persistence():
    settings = Settings(_env_file=None, app_env="development")
    repository = get_verification_repository(Provider(Store()), settings)
    assert repository.event_retention_period is None
    assert repository.idempotency_retention_period is None


def test_normal_prototype_dependency_supplies_both_approved_periods():
    settings = Settings(
        _env_file=None,
        app_env="development",
        demo_mode=True,
        demo_verification_event_retention_days=30,
        demo_verification_idempotency_retention_days=30,
    )
    repository = get_verification_repository(Provider(Store()), settings)
    assert repository.event_retention_period == timedelta(days=30)
    assert repository.idempotency_retention_period == timedelta(days=30)


def test_demo_mode_disabled_disables_retention_authorization():
    settings = Settings(
        _env_file=None,
        app_env="development",
        demo_mode=False,
        demo_verification_event_retention_days=30,
        demo_verification_idempotency_retention_days=30,
    )
    repository = get_verification_repository(Provider(Store()), settings)
    assert repository.event_retention_period is None
    assert repository.idempotency_retention_period is None


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_prototype_retention_cannot_be_configured_outside_prototype_environments(environment):
    with pytest.raises(ValueError, match="Prototype verification retention"):
        Settings(
            _env_file=None,
            app_env=environment,
            demo_mode=False,
            demo_verification_event_retention_days=30,
            demo_verification_idempotency_retention_days=30,
        )


def test_production_without_retention_configuration_keeps_it_unset():
    # Other production requirements are checked independently; no retention default
    # is inserted into production settings.
    settings = Settings(
        _env_file=None,
        app_env="production",
        catalog_storage_backend="firestore",
        ai_rate_limit_backend="firestore",
        api_rate_limit_backend="firestore",
        demo_mode=False,
        firebase_project_id="synthetic-project",
        google_cloud_project="synthetic-project",
        allowed_origins=["https://example.gov.lk"],
        trusted_hosts=["api.example.gov.lk"],
        gemini_api_key="synthetic-test-value",
    )
    assert settings.demo_verification_event_retention_days is None
    assert settings.demo_verification_idempotency_retention_days is None
    repository = get_verification_repository(Provider(Store()), settings)
    assert repository.event_retention_period is None
    assert repository.idempotency_retention_period is None
