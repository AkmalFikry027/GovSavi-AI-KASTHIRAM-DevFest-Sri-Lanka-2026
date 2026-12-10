"""API integration tests for /api/v1/services and /api/v1/departments endpoints."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_api_list_services():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/services")
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 5
        assert len(data["items"]) == 5
        assert data["selected_language"] == "en"


@pytest.mark.anyio
async def test_api_list_services_with_pagination():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/services?limit=2&offset=0")
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 5
        assert len(data["items"]) == 2
        assert data["limit"] == 2
        assert data["offset"] == 0


@pytest.mark.anyio
async def test_api_list_services_filter_department():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/services?department_id=dept_immigration")
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 1
        assert data["items"][0]["service_id"] == "srv_passport_ordinary"


@pytest.mark.anyio
async def test_api_list_services_filter_category():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/services?category=identity_and_travel")
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 2
        assert {item["service_id"] for item in data["items"]} == {
            "srv_passport_ordinary",
            "srv_nic_application",
        }


@pytest.mark.anyio
async def test_api_list_services_language_sinhala():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/services?lang=si")
        assert res.status_code == 200
        data = res.json()
        assert data["selected_language"] == "si"
        assert any("විදේශ ගමන් බලපත්‍ර" in item["title"] for item in data["items"])


@pytest.mark.anyio
async def test_api_list_services_language_tamil():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/services?lang=ta")
        assert res.status_code == 200
        data = res.json()
        assert data["selected_language"] == "ta"
        assert any("கடவுச்சீட்டு" in item["title"] for item in data["items"])


@pytest.mark.anyio
async def test_api_search_services_english():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/services/search?q=passport")
        assert res.status_code == 200
        data = res.json()
        assert data["query"] == "passport"
        assert data["total"] >= 1
        assert any(item["service_id"] == "srv_passport_ordinary" for item in data["items"])


@pytest.mark.anyio
async def test_api_search_services_sinhala():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/services/search?q=උප්පැන්න&lang=si")
        assert res.status_code == 200
        data = res.json()
        assert data["selected_language"] == "si"
        assert data["total"] >= 1
        assert any(item["service_id"] == "srv_birth_certificate_copy" for item in data["items"])


@pytest.mark.anyio
async def test_api_get_service_detail_success():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/services/srv_passport_ordinary")
        assert res.status_code == 200
        data = res.json()
        assert data["service_id"] == "srv_passport_ordinary"
        assert data["is_demo"] is True
        assert data["department"] is not None
        assert data["department"]["department_id"] == "dept_immigration"
        assert "source_metadata" in data
        assert data["source_metadata"]["verification_status"] == "verified_official"
        assert data["source_metadata"]["last_reviewed_date"] == "2026-12-08"
        assert data["source_metadata"]["source_references"]
        assert [step["step_number"] for step in data["application_steps"]] == [1, 2, 3, 4]
        assert data["record_version"] == 2
        assert len(data["required_documents"]) > 0
        assert len(data["eligibility"]) > 0
        assert data["fee_structure"]["is_free"] is False


@pytest.mark.anyio
async def test_api_get_service_detail_not_found():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/services/nonexistent_service_123")
        assert res.status_code == 404
        data = res.json()
        assert data["error"]["code"] == "RESOURCE_NOT_FOUND"


@pytest.mark.anyio
async def test_api_get_unpublished_service_not_found():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/services/srv_draft_unreleased_scheme")
        assert res.status_code == 404


@pytest.mark.anyio
async def test_api_list_departments():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/departments")
        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 5
        assert len(data["items"]) == 5
        assert any(item["department_id"] == "dept_immigration" for item in data["items"])


@pytest.mark.anyio
async def test_api_get_department_detail():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/departments/dept_immigration?lang=si")
        assert res.status_code == 200
        data = res.json()
        assert data["department_id"] == "dept_immigration"
        assert data["selected_language"] == "si"
        assert "ආගමන හා විගමන" in data["name"]


@pytest.mark.anyio
async def test_api_get_department_not_found():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/departments/dept_unknown_xyz")
        assert res.status_code == 404


@pytest.mark.anyio
async def test_api_list_services_marks_unverified_records():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/services")

    assert res.status_code == 200
    records = {item["service_id"]: item for item in res.json()["items"]}
    unverified_ids = {
        "srv_tin_registration",
        "srv_nic_application",
        "srv_senior_pension",
    }
    assert {
        service_id
        for service_id, item in records.items()
        if item["verification_status"] == "unverified"
    } == unverified_ids
    assert all(records[service_id]["review_due_date"] for service_id in unverified_ids)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "service_id",
    ["srv_tin_registration", "srv_nic_application", "srv_senior_pension"],
)
async def test_api_get_unverified_service_shows_status(service_id):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get(f"/api/v1/services/{service_id}")

    assert res.status_code == 200
    data = res.json()
    assert data["source_metadata"]["verification_status"] == "unverified"
    assert data["source_metadata"]["review_due_date"]
