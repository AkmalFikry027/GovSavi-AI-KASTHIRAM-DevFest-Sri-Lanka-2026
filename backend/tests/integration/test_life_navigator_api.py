"""Public, guest-accessible Life Navigator route contracts."""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.shared.dependencies.catalog import get_catalog_repository


def _client(repository: InMemoryCatalogRepository | None = None) -> TestClient:
    application = create_app(Settings(_env_file=None, app_env="testing", demo_mode=True))
    application.dependency_overrides[get_catalog_repository] = lambda: (
        repository or InMemoryCatalogRepository()
    )
    return TestClient(application)


def test_guest_can_list_and_read_localized_events() -> None:
    with _client() as client:
        events = client.get("/api/v1/life-navigator/events?lang=si")
        event = client.get("/api/v1/life-navigator/events/new_birth?lang=ta")

    assert events.status_code == 200
    assert events.json()["selected_language"] == "si"
    assert event.status_code == 200
    assert event.json()["selected_language"] == "ta"
    assert event.json()["recommended_service_ids"] == ["srv_birth_certificate_copy"]


def test_detection_contract_includes_catalogue_recommendation_and_local_disclaimer() -> None:
    with _client() as client:
        response = client.post(
            "/api/v1/life-navigator/detect",
            json={"query": "birth certificate copy", "lang": "en"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["selected_language"] == "en"
    assert body["items"][0]["event_id"] == "new_birth"
    assert body["recommended_services"][0]["service_id"] == "srv_birth_certificate_copy"
    assert "synthetic" in body["disclaimer"].lower()


def test_unknown_event_and_unsupported_language_use_shared_safe_error_envelope() -> None:
    with _client() as client:
        missing = client.get("/api/v1/life-navigator/events/private-event")
        unsupported = client.get("/api/v1/life-navigator/events?lang=fr")

    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert "private-event" not in missing.text
    assert unsupported.status_code == 422
    assert unsupported.json()["error"]["code"] == "INVALID_REQUEST"


def test_unpublished_catalogue_service_is_not_suggested() -> None:
    with _client(InMemoryCatalogRepository(services=[], departments=[])) as client:
        response = client.post(
            "/api/v1/life-navigator/detect",
            json={"query": "birth certificate", "lang": "en"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["items"][0]["recommended_service_ids"] == []
    assert body["recommended_services"] == []
