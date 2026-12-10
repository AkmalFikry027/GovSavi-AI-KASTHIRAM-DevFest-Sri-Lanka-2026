"""Server-boundary regression tests; every sensitive-looking value is synthetic."""

import logging

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions.exceptions import InvalidRequestError
from app.main import create_app
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.life_navigator.service import LifeNavigatorService
from app.shared.schemas.domain import SupportedLanguage

SYNTHETIC_INPUTS = (
    "birth NIC 199012345678",
    "birth NIC 1990 1234 5678",
    "birth NIC 901234567V",
    "passport N1234567",
    "birth citizen@example.invalid",
    "birth +94 77 123 4567",
    "birth phone 011 234 5678",
    "birth password=synthetic-private-value",
    "birth password synthetic-private-value",
    "birth OTP 123456",
    "birth PIN 1234",
    "birth bank account number 123456",
    "birth bank account: 123456",
    "birth identity document says synthetic-private-value",
    "birth medical record contains synthetic-private-value",
    "birth මුරපදය: synthetic-private-value",
    "birth கடவுச்சொல்: synthetic-private-value",
    "birth\u202e private",
)


@pytest.mark.parametrize("query", SYNTHETIC_INPUTS)
@pytest.mark.parametrize("language", ["en", "si", "ta"])
def test_sensitive_request_never_echoes_or_logs_input(query, language, caplog):
    application = create_app(Settings(_env_file=None, app_env="testing", demo_mode=True))
    with caplog.at_level(logging.INFO), TestClient(application) as client:
        response = client.post(
            "/api/v1/life-navigator/detect", json={"query": query, "lang": language}
        )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_REQUEST"
    assert query not in response.text
    assert query not in caplog.text
    assert "synthetic-private-value" not in response.text + caplog.text
    assert response.json()["request_id"] == response.headers["x-request-id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("query", SYNTHETIC_INPUTS)
async def test_direct_service_call_also_rejects_sensitive_input(query):
    service = LifeNavigatorService(InMemoryCatalogRepository())
    with pytest.raises(InvalidRequestError):
        await service.detect(query, SupportedLanguage.ENGLISH)


@pytest.mark.parametrize("query", ["  ", " x "])
def test_normalized_empty_or_short_input_is_rejected(query):
    with TestClient(create_app(Settings(_env_file=None, app_env="testing"))) as client:
        response = client.post("/api/v1/life-navigator/detect", json={"query": query})
    assert response.status_code == 422


@pytest.mark.parametrize(
    ("query", "language", "event"),
    [
        ("birth certificate", "en", "new_birth"),
        ("Divisional Secretariat birth certificate service", "en", "new_birth"),
        ("උප්පැන්න", "si", "new_birth"),
        ("கடவுச்சீட்டு", "ta", "international_travel"),
        ("passport ගැන", "si", "international_travel"),
        ("civil service retirement pension", "en", "retirement"),
    ],
)
def test_general_multilingual_questions_remain_usable(query, language, event):
    with TestClient(create_app(Settings(_env_file=None, app_env="testing"))) as client:
        response = client.post(
            "/api/v1/life-navigator/detect", json={"query": query, "lang": language}
        )
    assert response.status_code == 200
    assert response.json()["items"][0]["event_id"] == event


@pytest.mark.parametrize("path", ["/events", "/events/new_birth"])
def test_get_language_is_explicitly_validated(path):
    with TestClient(create_app(Settings(_env_file=None, app_env="testing"))) as client:
        response = client.get(f"/api/v1/life-navigator{path}?lang=fr")
    assert response.status_code == 422
