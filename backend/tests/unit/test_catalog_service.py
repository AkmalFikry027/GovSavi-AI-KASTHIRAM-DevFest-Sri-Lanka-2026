"""Tests for catalog repository and service layer."""

import pytest

from app.modules.catalog.models import ServiceCategory
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.catalog.service import CatalogService
from app.shared.schemas.domain import SupportedLanguage


@pytest.fixture
def catalog_service() -> CatalogService:
    repo = InMemoryCatalogRepository()
    return CatalogService(repository=repo)


@pytest.mark.asyncio
async def test_list_services_default(catalog_service: CatalogService):
    response = await catalog_service.list_services()
    assert response.total == 4  # 4 published services in demo data (1 draft is excluded)
    assert len(response.items) == 4
    assert response.selected_language == SupportedLanguage.ENGLISH
    assert any("Passport" in item.title for item in response.items)


@pytest.mark.asyncio
async def test_list_services_pagination(catalog_service: CatalogService):
    response = await catalog_service.list_services(limit=2, offset=0)
    assert response.total == 4
    assert len(response.items) == 2

    response_p2 = await catalog_service.list_services(limit=2, offset=2)
    assert len(response_p2.items) == 2
    assert response.items[0].service_id != response_p2.items[0].service_id


@pytest.mark.asyncio
async def test_filter_by_department(catalog_service: CatalogService):
    response = await catalog_service.list_services(department_id="dept_immigration")
    assert response.total == 1
    assert response.items[0].service_id == "srv_passport_ordinary"


@pytest.mark.asyncio
async def test_filter_by_category(catalog_service: CatalogService):
    response = await catalog_service.list_services(category=ServiceCategory.IDENTITY_AND_TRAVEL)
    assert response.total == 1
    assert response.items[0].service_id == "srv_passport_ordinary"


@pytest.mark.asyncio
async def test_get_service_detail(catalog_service: CatalogService):
    detail = await catalog_service.get_service("srv_passport_ordinary")
    assert detail is not None
    assert detail.service_id == "srv_passport_ordinary"
    assert detail.department is not None
    assert detail.department.department_id == "dept_immigration"
    assert len(detail.required_documents) > 0
    assert len(detail.eligibility) > 0
    assert detail.fee_structure is not None
    assert detail.fee_structure.is_free is False
    assert len(detail.fee_structure.fees) > 0


@pytest.mark.asyncio
async def test_get_nonexistent_service(catalog_service: CatalogService):
    detail = await catalog_service.get_service("srv_nonexistent")
    assert detail is None


@pytest.mark.asyncio
async def test_get_unpublished_service_excluded(catalog_service: CatalogService):
    # srv_draft_unreleased_scheme exists in demo fixtures but is_published=False
    detail = await catalog_service.get_service("srv_draft_unreleased_scheme")
    assert detail is None


@pytest.mark.asyncio
async def test_search_services_english(catalog_service: CatalogService):
    result = await catalog_service.search_services(query="passport")
    assert result.total >= 1
    assert any(item.service_id == "srv_passport_ordinary" for item in result.items)


@pytest.mark.asyncio
async def test_search_services_sinhala(catalog_service: CatalogService):
    result = await catalog_service.search_services(query="ගමන් බලපත්‍ර", lang="si")
    assert result.total >= 1
    assert result.selected_language == SupportedLanguage.SINHALA
    assert any("ගමන් බලපත්‍ර" in item.title for item in result.items)


@pytest.mark.asyncio
async def test_search_services_tamil(catalog_service: CatalogService):
    result = await catalog_service.search_services(query="கடவுச்சீட்டு", lang="ta")
    assert result.total >= 1
    assert result.selected_language == SupportedLanguage.TAMIL
    assert any("கடவுச்சீட்டு" in item.title for item in result.items)


@pytest.mark.asyncio
async def test_search_services_by_keyword(catalog_service: CatalogService):
    result = await catalog_service.search_services(query="RAMIS")
    assert result.total == 1
    assert result.items[0].service_id == "srv_tin_registration"


@pytest.mark.asyncio
async def test_list_departments(catalog_service: CatalogService):
    depts = await catalog_service.list_departments()
    assert depts.total == 4
    assert len(depts.items) == 4
    dept_ids = {d.department_id for d in depts.items}
    assert "dept_immigration" in dept_ids
    assert "dept_pensions" in dept_ids


@pytest.mark.asyncio
async def test_language_fallback_handling(catalog_service: CatalogService):
    # Non-supported language falls back to English with flag set
    response = await catalog_service.list_services(lang="fr")
    assert response.selected_language == SupportedLanguage.ENGLISH
    assert response.fallback_applied is True
