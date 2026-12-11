"""Firestore Emulator coverage for the public government catalogue repository."""

from __future__ import annotations

import os
from collections.abc import Generator
from typing import Any
from uuid import uuid4

import pytest

from app.core.config.settings import Settings
from app.db.firestore import FirestoreClientProvider
from app.modules.catalog.firestore_repository import (
    DEPARTMENTS_COLLECTION,
    SERVICES_COLLECTION,
    FirestoreCatalogRepository,
)
from app.modules.catalog.fixtures import get_demo_departments, get_demo_services
from app.modules.catalog.models import ServiceCategory

pytestmark = pytest.mark.integration

PROJECT_ID = "demo-govsavi-catalog"
FIRESTORE_HOST = "127.0.0.1:18180"


@pytest.fixture
def catalogue_emulator() -> Generator[tuple[FirestoreCatalogRepository, Any, str], None, None]:
    if os.environ.get("GOVSAVI_RUN_CATALOG_EMULATOR_TESTS") != "1":
        pytest.skip("Run scripts/test_catalog_emulator.sh for Firestore Emulator coverage")
    if (
        os.environ.get("GOOGLE_CLOUD_PROJECT") != PROJECT_ID
        or os.environ.get("FIRESTORE_EMULATOR_HOST") != FIRESTORE_HOST
    ):
        pytest.fail("Catalogue emulator tests must use the fixed demo project and localhost")

    settings = Settings(
        _env_file=None,
        app_env="testing",
        firebase_project_id=PROJECT_ID,
        google_cloud_project=PROJECT_ID,
        firestore_emulator_host=FIRESTORE_HOST,
    )
    provider = FirestoreClientProvider(settings)
    client = provider.get_client()
    repository = FirestoreCatalogRepository(provider)
    suffix = uuid4().hex
    try:
        yield repository, client, suffix
    finally:
        for service_id in (
            f"srv_catalog_{suffix}_a",
            f"srv_catalog_{suffix}_b",
            f"srv_catalog_{suffix}_c",
        ):
            client.collection(SERVICES_COLLECTION).document(service_id).delete()
        client.collection(DEPARTMENTS_COLLECTION).document(f"dept_catalog_{suffix}").delete()
        provider.close()


@pytest.mark.asyncio
async def test_catalogue_emulator_filters_pages_searches_and_excludes_unpublished(
    catalogue_emulator: tuple[FirestoreCatalogRepository, Any, str],
) -> None:
    repository, client, suffix = catalogue_emulator
    department_id = f"dept_catalog_{suffix}"
    department = get_demo_departments()[0].model_copy(
        update={"department_id": department_id, "is_active": True}
    )
    client.collection(DEPARTMENTS_COLLECTION).document(department_id).set(
        department.model_dump(mode="json")
    )

    templates = [get_demo_services()[0]] * 3
    service_ids = [f"srv_catalog_{suffix}_{key}" for key in ("a", "b", "c")]
    for index, template in enumerate(templates):
        service = template.model_copy(
            update={
                "service_id": service_ids[index],
                "department_id": department_id,
                "is_published": index != 2,
            }
        )
        client.collection(SERVICES_COLLECTION).document(service_ids[index]).set(
            service.model_dump(mode="json")
        )

    page, total = await repository.list_services(
        category=ServiceCategory.IDENTITY_AND_TRAVEL,
        department_id=department_id,
        limit=1,
        offset=1,
    )
    assert total == 2
    assert [service.service_id for service in page] == [service_ids[1]]

    search_page, search_total = await repository.search_services(
        "passport",
        category=ServiceCategory.IDENTITY_AND_TRAVEL,
        department_id=department_id,
        limit=1,
        offset=1,
    )
    assert search_total == 2
    assert [service.service_id for service in search_page] == [service_ids[1]]

    assert await repository.get_service("srv_catalog_missing") is None
    departments, department_total = await repository.list_departments(
        limit=10,
        offset=0,
        active_only=True,
    )
    assert department_total >= 1
    assert any(item.department_id == department_id for item in departments)
