"""Life Navigator detection remains tied to published catalogue records."""

import pytest

from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.life_navigator.service import LifeNavigatorService
from app.shared.schemas.domain import SupportedLanguage


@pytest.fixture
def navigator() -> LifeNavigatorService:
    return LifeNavigatorService(InMemoryCatalogRepository())


@pytest.mark.asyncio
async def test_birth_detection_recommends_published_catalogue_service(navigator):
    result = await navigator.detect("newborn birth certificate", SupportedLanguage.ENGLISH)

    assert [event.event_id for event in result.items] == ["new_birth"]
    assert [service.service_id for service in result.recommended_services] == [
        "srv_birth_certificate_copy"
    ]
    assert result.recommended_services[0].required_document_ids == ()
    assert result.recommended_services[0].application_step_count == 4


@pytest.mark.asyncio
async def test_travel_and_retirement_recommendations_keep_canonical_ids(navigator):
    travel = await navigator.detect("passport travel abroad", SupportedLanguage.ENGLISH)
    retirement = await navigator.detect("senior pension retirement", SupportedLanguage.ENGLISH)

    assert {item.service_id for item in travel.recommended_services} == {
        "srv_passport_ordinary",
        "srv_nic_application",
    }
    assert [item.service_id for item in retirement.recommended_services] == ["srv_senior_pension"]


@pytest.mark.asyncio
async def test_detection_is_localized_and_disclaimer_matches_language(navigator):
    sinhala = await navigator.detect("උප්පැන්න", SupportedLanguage.SINHALA)
    tamil = await navigator.detect("கடவுச்சீட்டு", SupportedLanguage.TAMIL)

    assert sinhala.selected_language is SupportedLanguage.SINHALA
    assert "කෘත්‍රිම" in sinhala.disclaimer
    assert sinhala.recommended_services[0].title.startswith("උප්පැන්න")
    assert tamil.selected_language is SupportedLanguage.TAMIL
    assert "செயற்கை" in tamil.disclaimer
    assert "கடவுச்சீட்டு" in tamil.recommended_services[0].title


@pytest.mark.asyncio
async def test_unknown_or_substring_only_query_returns_no_recommendations(navigator):
    unknown = await navigator.detect("unrelated garden question", SupportedLanguage.ENGLISH)
    substring = await navigator.detect("passporting process", SupportedLanguage.ENGLISH)

    assert unknown.items == ()
    assert unknown.recommended_services == ()
    assert substring.items == ()
    assert substring.recommended_services == ()


@pytest.mark.asyncio
async def test_event_response_filters_unpublished_recommendation_ids():
    repository = InMemoryCatalogRepository(services=[], departments=[])
    navigator = LifeNavigatorService(repository)

    event = await navigator.get_event("new_birth", SupportedLanguage.ENGLISH)
    detection = await navigator.detect("birth", SupportedLanguage.ENGLISH)

    assert event is not None
    assert event.recommended_service_ids == ()
    assert detection.items[0].recommended_service_ids == ()
    assert detection.recommended_services == ()
