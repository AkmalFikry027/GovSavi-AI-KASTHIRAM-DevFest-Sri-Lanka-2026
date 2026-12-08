"""Tests for catalogue repository configuration and safe Firestore failures."""

import logging

import pytest

from app.core.config import Settings
from app.db import FirestoreClientProvider
from app.modules.catalog.firestore_repository import FirestoreCatalogRepository
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.shared.dependencies.catalog import build_catalog_repository

SENSITIVE_SDK_MESSAGE = "synthetic-firestore-private-details"


def test_catalogue_backend_defaults_to_in_memory() -> None:
    settings = Settings(_env_file=None)
    provider = FirestoreClientProvider(settings)

    repository = build_catalog_repository(settings, provider)

    assert isinstance(repository, InMemoryCatalogRepository)


def test_catalogue_backend_selects_firestore_when_configured() -> None:
    settings = Settings(_env_file=None, catalog_storage_backend="firestore")
    provider = FirestoreClientProvider(settings)

    repository = build_catalog_repository(settings, provider)

    assert isinstance(repository, FirestoreCatalogRepository)


@pytest.mark.asyncio
@pytest.mark.parametrize("failure_point", ["collection", "where", "stream"])
async def test_firestore_query_errors_are_logged_without_raw_exception(
    caplog: pytest.LogCaptureFixture,
    failure_point: str,
) -> None:
    class BrokenQuery:
        def where(self, *_args, **_kwargs):
            if failure_point == "where":
                raise RuntimeError(SENSITIVE_SDK_MESSAGE)
            return self

        def stream(self):
            if failure_point == "stream":
                raise RuntimeError(SENSITIVE_SDK_MESSAGE)
            return []

    class Client:
        def collection(self, _name: str) -> BrokenQuery:
            if failure_point == "collection":
                raise RuntimeError(SENSITIVE_SDK_MESSAGE)
            return BrokenQuery()

    class Provider:
        def get_client(self) -> Client:
            return Client()

    repository = FirestoreCatalogRepository(Provider())  # type: ignore[arg-type]

    with caplog.at_level(logging.ERROR):
        with pytest.raises(RuntimeError, match="Failed to query catalogue services"):
            await repository.list_services()

    assert SENSITIVE_SDK_MESSAGE not in caplog.text
    assert "RuntimeError" in caplog.text
