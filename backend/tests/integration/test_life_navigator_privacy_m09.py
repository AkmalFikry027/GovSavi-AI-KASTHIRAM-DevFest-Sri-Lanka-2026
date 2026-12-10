"""API/direct-service privacy regressions with synthetic values only."""

import logging

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions import InvalidRequestError
from app.main import create_app
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.life_navigator.service import LifeNavigatorService
from app.shared.schemas.domain import SupportedLanguage
from tests.privacy.test_life_event_input import PRIVATE_EXAMPLES


@pytest.mark.parametrize("value", PRIVATE_EXAMPLES)
@pytest.mark.parametrize("language", ["en", "si", "ta"])
def test_sensitive_query_never_reaches_response_or_log(value, language, caplog):
    with (
        caplog.at_level(logging.INFO),
        TestClient(
            create_app(Settings(_env_file=None, app_env="testing", demo_mode=True))
        ) as client,
    ):
        response = client.post(
            "/api/v1/life-navigator/detect",
            json={
                "query": value,
                "lang": language,
            },
        )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_REQUEST"
    assert value not in response.text + caplog.text
    assert "synthetic-value" not in response.text + caplog.text
    assert response.json()["request_id"] == response.headers["x-request-id"]
    assert all("input" not in detail for detail in response.json()["error"]["details"])


@pytest.mark.asyncio
@pytest.mark.parametrize("value", PRIVATE_EXAMPLES)
async def test_direct_calls_cannot_bypass_privacy(value):
    with pytest.raises(InvalidRequestError):
        await LifeNavigatorService(InMemoryCatalogRepository()).detect(
            value, SupportedLanguage.ENGLISH
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("language", list(SupportedLanguage))
async def test_localized_titles_and_mixed_language_keep_service_links(language):
    navigator = LifeNavigatorService(InMemoryCatalogRepository())
    events = await navigator.list_events(language)
    for event in events.items:
        result = await navigator.detect(event.title, language)
        assert event.event_id in {item.event_id for item in result.items}
        assert result.recommended_services
    mixed = await navigator.detect("passport ගැන", language)
    assert "srv_passport_ordinary" in {item.service_id for item in mixed.recommended_services}
