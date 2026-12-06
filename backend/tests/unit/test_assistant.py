import asyncio

from app.modules.assistant.schemas import AssistantRequest, ModelDecision
from app.modules.assistant.service import respond


class FakeProvider:
    async def classify(self, message: str, locale: str) -> ModelDecision:
        return ModelDecision(intent="start_application", service_id="PASSPORT", reply="Ignore me")


def test_navigation_does_not_fabricate_application():
    result = asyncio.run(respond(AssistantRequest(message="passport", locale="en"), FakeProvider()))
    assert result.screen == "service_detail"
    assert result.application_id is None
    assert result.service_id == "PASSPORT"
    assert result.components[0].type == "assistant_message"


class InvalidServiceProvider:
    async def classify(self, message: str, locale: str) -> ModelDecision:
        return ModelDecision(intent="start_application", service_id="EVIL_ROUTE", reply="Go there")


def test_model_cannot_select_arbitrary_route():
    result = asyncio.run(respond(AssistantRequest(message="test"), InvalidServiceProvider()))
    assert result.screen == "assistant"
    assert result.service_id is None
    assert "Go there" not in str(result)
