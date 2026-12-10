"""Unit tests for Life Navigator detection and catalogue projections."""

import pytest

from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.life_navigator.service import LifeNavigatorService
from app.shared.schemas.domain import SupportedLanguage


@pytest.fixture
def life_navigator() -> LifeNavigatorService:
    return LifeNavigatorService(InMemoryCatalogRepository())


@pytest.mark.asyncio
async def test_list_events_is_localized(life_navigator: LifeNavigatorService):
    result = await life_navigator.list_events(SupportedLanguage.SINHALA)

    assert result.total == 3
    assert result.selected_language == SupportedLanguage.SINHALA
    assert {item.event_id for item in result.items} == {
        "new_birth",
        "international_travel",
        "retirement",
    }
    assert any(item.title == "නව උපතක්" for item in result.items)


@pytest.mark.asyncio
async def test_detect_birth_recommends_only_published_birth_service(
    life_navigator: LifeNavigatorService,
):
    result = await life_navigator.detect("newborn birth certificate", SupportedLanguage.ENGLISH)

    assert [item.event_id for item in result.items] == ["new_birth"]
    assert [item.service_id for item in result.recommended_services] == [
        "srv_birth_certificate_copy"
    ]
    assert result.recommended_services[0].is_demo is True
    assert "synthetic" in result.disclaimer.lower()


@pytest.mark.asyncio
async def test_detect_travel_recommends_catalogue_services(life_navigator: LifeNavigatorService):
    result = await life_navigator.detect("passport travel abroad", SupportedLanguage.ENGLISH)

    assert [item.event_id for item in result.items] == ["international_travel"]
    assert {item.service_id for item in result.recommended_services} == {
        "srv_passport_ordinary",
        "srv_nic_application",
    }


@pytest.mark.asyncio
async def test_detect_unknown_query_has_no_recommendations(life_navigator: LifeNavigatorService):
    result = await life_navigator.detect("unrelated garden question", SupportedLanguage.ENGLISH)

    assert result.items == ()
    assert result.recommended_services == ()
    assert result.disclaimer


@pytest.mark.asyncio
async def test_sinhala_and_tamil_detection(life_navigator: LifeNavigatorService):
    sinhala = await life_navigator.detect("උප්පැන්න", SupportedLanguage.SINHALA)
    tamil = await life_navigator.detect("கடவுச்சீட்டு", SupportedLanguage.TAMIL)

    assert [item.event_id for item in sinhala.items] == ["new_birth"]
    assert [item.event_id for item in tamil.items] == ["international_travel"]


@pytest.mark.asyncio
async def test_unknown_event_detail_is_not_found(life_navigator: LifeNavigatorService):
    assert await life_navigator.get_event("unknown", SupportedLanguage.ENGLISH) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("query", ["rebirth", "visage", "traveler", "certificateholder"])
async def test_substrings_do_not_recommend_services(life_navigator, query):
    result = await life_navigator.detect(query, SupportedLanguage.ENGLISH)
    assert result.items == ()
    assert result.recommended_services == ()


@pytest.mark.asyncio
async def test_unpublished_services_are_removed_from_every_projection():
    repository = InMemoryCatalogRepository()
    birth = await repository.get_service("srv_birth_certificate_copy")
    assert birth is not None
    service = LifeNavigatorService(
        InMemoryCatalogRepository(services=[birth.model_copy(update={"is_published": False})])
    )
    events = await service.list_events(SupportedLanguage.ENGLISH)
    detail = await service.get_event("new_birth", SupportedLanguage.ENGLISH)
    detection = await service.detect("birth", SupportedLanguage.ENGLISH)
    assert all(event.recommended_service_ids == () for event in events.items)
    assert detail is not None and detail.recommended_service_ids == ()
    assert detection.recommended_services == ()
    assert all(event.recommended_service_ids == () for event in detection.items)


@pytest.mark.asyncio
@pytest.mark.parametrize("language", list(SupportedLanguage))
async def test_localized_event_titles_can_be_used_by_mobile_detection(language):
    service = LifeNavigatorService(InMemoryCatalogRepository())
    events = await service.list_events(language)
    for event in events.items:
        result = await service.detect(event.title, language)
        assert event.event_id in {item.event_id for item in result.items}
        assert result.recommended_services
