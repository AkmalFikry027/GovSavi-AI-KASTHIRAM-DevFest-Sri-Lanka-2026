"""Unit tests for the minimal GovSavi FastAPI application foundation."""

import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client() -> TestClient:
    """Return a TestClient bound to a fresh FastAPI application instance."""
    return TestClient(create_app())


@pytest.mark.unit
def test_create_app_returns_fastapi_instance() -> None:
    """Verify the application factory returns a FastAPI instance."""
    application = create_app()
    assert isinstance(application, FastAPI)


@pytest.mark.unit
def test_create_app_returns_independent_instances() -> None:
    """Verify repeated factory calls return distinct application instances."""
    first_app = create_app()
    second_app = create_app()

    assert first_app is not second_app


@pytest.mark.unit
def test_application_metadata_matches_approved_values() -> None:
    """Verify FastAPI title, description, and version match the approved baseline."""
    application = create_app()

    assert application.title == "GovSavi API"
    assert (
        application.description
        == "Backend API for the GovSavi government service navigation platform."
    )
    assert application.version == "0.1.0"


@pytest.mark.unit
def test_health_endpoint_returns_200_ok(client: TestClient) -> None:
    """Verify GET /api/v1/health returns HTTP 200 OK."""
    response = client.get("/api/v1/health")

    assert response.status_code == 200


@pytest.mark.unit
def test_health_endpoint_matches_expected_json_schema(client: TestClient) -> None:
    """Verify GET /api/v1/health returns the exact expected liveness payload."""
    response = client.get("/api/v1/health")

    assert response.json() == {
        "status": "ok",
        "service": "GovSavi",
        "version": "0.1.0",
    }


@pytest.mark.unit
def test_health_endpoint_returns_json_content_type(client: TestClient) -> None:
    """Verify GET /api/v1/health responds with application/json content type."""
    response = client.get("/api/v1/health")

    assert response.headers["content-type"].startswith("application/json")


@pytest.mark.unit
@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_health_endpoint_rejects_unsupported_methods(
    client: TestClient,
    method: str,
) -> None:
    """Verify unsupported HTTP methods on /api/v1/health return HTTP 405."""
    response = client.request(method, "/api/v1/health")

    assert response.status_code == 405


@pytest.mark.unit
def test_unknown_api_route_returns_404(client: TestClient) -> None:
    """Verify requests to an unregistered v1 API route return HTTP 404."""
    response = client.get("/api/v1/nonexistent")

    assert response.status_code == 404


@pytest.mark.unit
def test_openapi_includes_versioned_health_endpoint(client: TestClient) -> None:
    """Verify OpenAPI schema exposes GET /api/v1/health."""
    response = client.get("/openapi.json")

    assert response.status_code == 200
    openapi_spec = response.json()
    assert "/api/v1/health" in openapi_spec["paths"]
    assert "get" in openapi_spec["paths"]["/api/v1/health"]


@pytest.mark.unit
def test_live_openapi_matches_checked_in_versioned_contract(client: TestClient) -> None:
    """Keep the committed Flutter contract in sync with the FastAPI schema."""
    response = client.get("/openapi.json")
    repository_root = Path(__file__).resolve().parents[3]
    snapshot_path = repository_root / "docs" / "api" / "openapi-v1.json"
    if not snapshot_path.is_file():
        pytest.skip("OpenAPI snapshot is outside the isolated backend image build context")
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))

    assert response.status_code == 200
    assert response.json() == snapshot


@pytest.mark.unit
def test_health_endpoint_succeeds_without_authentication(client: TestClient) -> None:
    """Verify GET /api/v1/health is accessible without authentication headers."""
    response = client.get("/api/v1/health", headers={})

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
