"""HTTP contract tests for the public journey preview endpoint."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.shared.dependencies.catalog import get_catalog_service


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_preview_endpoint_returns_catalogue_backed_non_persistent_contract():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/v1/journeys/preview",
            json={"service_id": "srv_passport_ordinary", "language": "en"},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["persistent"] is False
    assert payload["service"]["service_id"] == "srv_passport_ordinary"
    assert [step["step_number"] for step in payload["steps"]] == [1, 2, 3, 4]
    assert payload["required_documents"][0]["document_id"] == "doc_nic"
    assert payload["provenance"]["verification_status"] == "verified_official"
    assert payload["is_demo"] is True
    assert payload["selected_language"] == "en"


@pytest.mark.anyio
async def test_preview_endpoint_localizes_tamil():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/v1/journeys/preview",
            json={"service_id": "srv_passport_ordinary", "language": "ta"},
        )

    assert response.status_code == 200
    assert response.json()["selected_language"] == "ta"
    assert "இலங்கை" in response.json()["service"]["title"]


@pytest.mark.anyio
async def test_preview_endpoint_defaults_to_english():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/v1/journeys/preview",
            json={"service_id": "srv_passport_ordinary"},
        )

    assert response.status_code == 200
    assert response.json()["selected_language"] == "en"


@pytest.mark.anyio
async def test_preview_endpoint_hides_unknown_and_unpublished_services():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        unknown = await client.post(
            "/api/v1/journeys/preview",
            json={"service_id": "unknown", "language": "en"},
        )
        unpublished = await client.post(
            "/api/v1/journeys/preview",
            json={"service_id": "srv_draft_unreleased_scheme", "language": "en"},
        )

    assert unknown.status_code == 404
    assert unknown.json()["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert unpublished.status_code == 404


@pytest.mark.anyio
@pytest.mark.parametrize(
    "payload",
    [
        {"service_id": "srv_passport_ordinary", "language": "fr"},
        {"service_id": "../private", "language": "en"},
        {"service_id": "srv_passport_ordinary", "language": "en", "citizen_id": "attacker-value"},
        {"service_id": ""},
        {"service_id": "s" * 101, "language": "en"},
    ],
)
async def test_preview_endpoint_rejects_invalid_or_unnecessary_request_fields(payload):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/v1/journeys/preview", json=payload)

    assert response.status_code == 422


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("payload", "expected_detail_code", "leaked_marker"),
    [
        ({"service_id": "../private-secret", "language": "en"}, "INVALID_FORMAT", "private-secret"),
        ({"service_id": "srv_passport_ordinary", "language": "fr"}, "UNSUPPORTED_VALUE", '"fr"'),
        (
            {
                "service_id": "srv_passport_ordinary",
                "language": "en",
                "citizen_id": "secret-citizen-123",
            },
            "INVALID_VALUE",
            "secret-citizen-123",
        ),
    ],
)
async def test_preview_endpoint_returns_safe_validation_error_details(
    payload: dict[str, object],
    expected_detail_code: str,
    leaked_marker: str,
):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/v1/journeys/preview", json=payload)

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "INVALID_REQUEST"
    assert isinstance(body.get("request_id"), str) and body["request_id"]
    details = body["error"]["details"]
    assert details
    assert details[0]["code"] == expected_detail_code
    assert isinstance(details[0]["location"], list)
    assert all(isinstance(part, (str, int)) for part in details[0]["location"])
    assert leaked_marker not in response.text


@pytest.mark.anyio
async def test_preview_endpoint_returns_safe_503_when_catalogue_unavailable():
    class UnavailableCatalogService:
        async def get_service_with_fallbacks(self, service_id: str, lang: str | None = None):
            del service_id, lang
            raise RuntimeError("firestore internal endpoint credentials-leak")

    app.dependency_overrides[get_catalog_service] = lambda: UnavailableCatalogService()
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/journeys/preview",
                json={"service_id": "srv_passport_ordinary", "language": "en"},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert body["error"]["message"] == "The service is temporarily unavailable."
    assert body["error"]["details"] == []
    assert isinstance(body.get("request_id"), str) and body["request_id"]
    assert "credentials-leak" not in response.text
    assert "firestore internal endpoint" not in response.text
