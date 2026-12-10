"""HTTP integration tests for the public Life Navigator API."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_list_life_events():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/life-navigator/events")

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 3
    assert payload["selected_language"] == "en"
    assert {item["event_id"] for item in payload["items"]} == {
        "new_birth",
        "international_travel",
        "retirement",
    }


@pytest.mark.anyio
async def test_get_life_event_in_sinhala():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/life-navigator/events/international_travel?lang=si")

    assert response.status_code == 200
    payload = response.json()
    assert payload["title"] == "අන්තර්ජාතික ගමන්"
    assert payload["selected_language"] == "si"


@pytest.mark.anyio
async def test_detect_life_event_returns_demo_disclaimer():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/v1/life-navigator/detect",
            json={"query": "passport for travel", "lang": "en"},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["items"][0]["event_id"] == "international_travel"
    assert "synthetic" in payload["disclaimer"].lower()
    assert all(service["is_demo"] for service in payload["recommended_services"])


@pytest.mark.anyio
async def test_detect_request_rejects_short_and_sensitive_input_shape():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        short = await client.post(
            "/api/v1/life-navigator/detect",
            json={"query": "x", "lang": "en"},
        )
        too_long = await client.post(
            "/api/v1/life-navigator/detect",
            json={"query": "x" * 101, "lang": "en"},
        )

    assert short.status_code == 422
    assert too_long.status_code == 422


@pytest.mark.anyio
async def test_unknown_life_event_returns_safe_not_found():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/life-navigator/events/unknown")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESOURCE_NOT_FOUND"
