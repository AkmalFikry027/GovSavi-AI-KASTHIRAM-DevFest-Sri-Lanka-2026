"""Tests for catalogue repository configuration and safe Firestore failures."""

import logging
from dataclasses import dataclass
from typing import Any

import pytest

from app.core.config import Settings
from app.db import FirestoreClientProvider
from app.modules.catalog.firestore_repository import FirestoreCatalogRepository
from app.modules.catalog.fixtures import get_demo_services
from app.modules.catalog.models import ServiceCategory
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.catalog.search import MAX_SEARCH_TERMS, expand_search_terms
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

        def count(self, **_kwargs):
            return self

        def get(self):
            if failure_point == "stream":
                return [FakeCountResult(0)]
            return []

        def order_by(self, *_args, **_kwargs):
            return self

        def offset(self, *_args, **_kwargs):
            return self

        def limit(self, *_args, **_kwargs):
            return self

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


@dataclass
class FakeCountResult:
    value: int


class FakeSnapshot:
    def __init__(self, data: dict[str, Any]) -> None:
        self._data = data

    def to_dict(self) -> dict[str, Any]:
        return self._data


class FakeQuery:
    def __init__(self, records: list[dict[str, Any]]) -> None:
        self._records = records
        self._filters: list[tuple[str, str, Any]] = []
        self._order_field: str | None = None
        self._offset = 0
        self._limit: int | None = None
        self.stream_limit: int | None = None

    def where(
        self,
        field: str | None = None,
        operator: str | None = None,
        value: Any = None,
        *,
        filter: Any = None,
    ) -> "FakeQuery":
        if filter is not None:
            field, operator, value = filter.field_path, filter.op_string, filter.value
        assert field is not None and operator is not None
        self._filters.append((field, operator, value))
        return self

    def _matching(self) -> list[dict[str, Any]]:
        records = self._records
        for field, operator, value in self._filters:
            if operator == "array_contains_any":
                records = [
                    record for record in records if set(record.get(field, ())).intersection(value)
                ]
            else:
                records = [record for record in records if record.get(field) == value]
        return records

    def count(self, *, alias: str) -> "FakeAggregateQuery":
        assert alias == "total"
        return FakeAggregateQuery(len(self._matching()))

    def order_by(self, field: str) -> "FakeQuery":
        self._order_field = field
        return self

    def offset(self, value: int) -> "FakeQuery":
        self._offset = value
        return self

    def limit(self, value: int) -> "FakeQuery":
        self._limit = value
        return self

    def stream(self) -> list[FakeSnapshot]:
        assert self._limit is not None and self._limit <= 50
        self.stream_limit = self._limit
        records = self._matching()
        if self._order_field:
            records.sort(key=lambda record: record[self._order_field])
        stop = self._offset + self._limit
        return [FakeSnapshot(record) for record in records[self._offset : stop]]


class FakeAggregateQuery:
    def __init__(self, value: int) -> None:
        self._value = value

    def get(self) -> list[FakeCountResult]:
        return [FakeCountResult(self._value)]


class FakeClient:
    def __init__(self, records_by_collection: dict[str, list[dict[str, Any]]]) -> None:
        self._records_by_collection = records_by_collection
        self.queries: dict[str, FakeQuery] = {}

    def collection(self, name: str) -> FakeQuery:
        query = FakeQuery(self._records_by_collection[name])
        self.queries[name] = query
        return query


class FakeProvider:
    def __init__(self, client: FakeClient) -> None:
        self._client = client

    def get_client(self) -> FakeClient:
        return self._client


@pytest.mark.asyncio
async def test_firestore_listing_counts_exact_matches_and_limits_page_reads() -> None:
    records = [service.model_dump(mode="json") for service in get_demo_services()]
    client = FakeClient({"government_services": records})
    repository = FirestoreCatalogRepository(FakeProvider(client))  # type: ignore[arg-type]

    services, total = await repository.list_services(
        category=ServiceCategory.IDENTITY_AND_TRAVEL,
        limit=1,
        offset=1,
    )

    assert total == 2
    assert len(services) == 1
    assert services[0].service_id == "srv_passport_ordinary"
    assert client.queries["government_services"].stream_limit == 1


@pytest.mark.asyncio
async def test_firestore_search_uses_bounded_index_terms_and_page_query() -> None:
    records = [service.model_dump(mode="json") for service in get_demo_services()]
    client = FakeClient({"government_services": records})
    repository = FirestoreCatalogRepository(FakeProvider(client))  # type: ignore[arg-type]

    services, total = await repository.search_services(
        "birth certificate",
        limit=10,
    )

    assert total == 1
    assert [service.service_id for service in services] == ["srv_birth_certificate_copy"]
    query = client.queries["government_services"]
    assert any(
        field == "search_keywords" and operator == "array_contains_any"
        for field, operator, _ in query._filters
    )
    assert query.stream_limit == 10


def test_search_terms_are_unicode_aware_and_limited_to_firestore_or_cap() -> None:
    terms = expand_search_terms("උප්පැන්න සහතිකයක් passport " * 20)

    assert "උප්පැන්න" in terms
    assert "passport" in terms
    assert len(terms) <= MAX_SEARCH_TERMS
