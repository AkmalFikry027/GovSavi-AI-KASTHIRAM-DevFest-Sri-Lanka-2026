"""API integration tests for /api/v1/services and /api/v1/departments endpoints."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.shared.schemas.domain import SupportedLanguage


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_api_list_services():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.get("/api/v1/services")
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 4
        assert len(data["items"]) == 4
        assert data["selected_language"] == "en"


@pytest.mark.anyio
async def test_api_list_services_with_pagination():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.get("/api/v1/services?limit=2&offset=0")
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 4
        assert len(data["items"]) == 2
        assert data["limit"] == 2
        assert data["offset"] == 0


@pytest.mark.anyio
async def test_api_list_services_filter_department():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.get("/api/v1/services?department_id=dept_immigration")
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 1
        assert data["items"][0]["service_id"] == "srv_passport_ordinary"


@pytest.mark.anyio
async def test_api_list_services_filter_category():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.get("/api/v1/services?category=identity_and_travel")
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 1
        assert data["items"][0]["service_id"] == "srv_passport_ordinary"


@pytest.mark.anyio
async def test_api_list_services_language_sinhala():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.get("/api/v1/services?lang=si")
        assert res.status_code == 200
        data = res.json()
        assert data["selected_language"] == "si"
        assert any("විදේශ ගමන් බලපත්‍ර" in item["title"] for item in data["items"])


@pytest.mark.anyio
async def test_api_list_services_language_tamil():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.get("/api/v1/services?lang=ta")
        assert res.status_code == 200
        data = res.json()
        assert data["selected_language"] == "ta"
        assert any("கடவுச்சீட்டு" in item["title"] for item in data["items"])


@pytest.mark.anyio
async def test_api_search_services_english():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.get("/api/v1/services/search?q=passport")
        assert res.status_code == 200
        data = res.json()
        assert data["query"] == "passport"
        assert data["total"] >= 1
        assert any(item["service_id"] == "srv_passport_ordinary" for item in data["items"])


@pytest.mark.anyio
async def test_api_search_services_sinhala():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.get("/api/v1/services/search?q=උප්පැන්න&lang=si")
        assert res.status_code == 200
        data = res.json()
        assert data["selected_language"] == "si"
        assert data["total"] >= 1
        assert any(item["service_id"] == "srv_birth_certificate_copy" for item in data["items"])


@pytest.mark.anyio
async def test_api_get_service_detail_success():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.get("/api/v1/services/srv_passport_ordinary")
        assert res.status_code == 200
        data = res.json()
        assert data["service_id"] == "srv_passport_ordinary"
        assert data["is_demo"] is True
        assert data["department"] is not None
        assert data["department"]["department_id"] == "dept_immigration"
        assert "source_metadata" in data
        assert "DEMO ONLY" in data["source_metadata"]["disclaimer"]
        assert len(data["required_documents"]) > 0
        assert len(data["eligibility"]) > 0
        assert data["fee_structure"]["is_free"] is False


@pytest.mark.anyio
async def test_api_get_service_detail_not_found():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.get("/api/v1/services/nonexistent_service_123")
        assert res.status_code == 404
        data = res.json()
        assert data["error"]["code"] == "RESOURCE_NOT_FOUND"


@pytest.mark.anyio
async def test_api_get_unpublished_service_not_found():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.get("/api/v1/services/srv_draft_unreleased_scheme")
        assert res.status_code == 404


@pytest.mark.anyio
async def test_api_list_departments():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.get("/api/v1/departments")
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 4
        assert len(data["items"]) == 4
        assert any(item["department_id"] == "dept_immigration" for item in data["items"])


@pytest.mark.anyio
async def test_api_get_department_detail():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.get("/api/v1/departments/dept_immigration?lang=si")
        assert res.status_code == 200
        data = res.json()
        assert data["department_id"] == "dept_immigration"
        assert data["selected_language"] == "si"
        assert "ආගමන හා විගමන" in data["name"]


@pytest.mark.anyio
async def test_api_get_department_not_found():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        res = await ac.get("/api/v1/departments/dept_unknown_xyz")
        assert res.status_code == 404
