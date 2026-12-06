from app.modules.catalog.service import get_service

from .providers.gemini import GeminiProvider
from .schemas import AssistantRequest, AssistantResponse, Component


async def respond(request: AssistantRequest, provider: GeminiProvider) -> AssistantResponse:
    decision = await provider.classify(request.message, request.locale)
    service = get_service(decision.service_id or "")
    if decision.intent == "start_application" and service:
        return AssistantResponse(
            intent=decision.intent, service_id=service.id, screen="service_detail",
            components=[
                Component(type="assistant_message", id="message_1", data={"text": "This is a practice service. Your application has not been started or submitted."}),
                Component(type="service_card", id="service_1", data={"service_id": service.id, "name": service.name, "official_url": service.official_url, "demo": True}),
            ],
        )
    if decision.intent == "service_information" and service:
        reply = f"{service.name} is a practice service. Check the official department website for current requirements."
    else:
        reply = "I could not identify a supported practice service. Please describe what you want to do."
    return AssistantResponse(intent=decision.intent if service else "unknown", service_id=service.id if service else None,
        components=[Component(type="assistant_message", id="message_1", data={"text": reply})])
