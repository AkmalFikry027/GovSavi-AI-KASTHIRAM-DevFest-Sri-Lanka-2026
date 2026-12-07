from app.modules.assistant.schemas import AssistantResponse, Component, ModelDecision
from app.modules.assistant.tool_registry import ToolRejected, invoke


def navigate(decision: ModelDecision) -> AssistantResponse:
    if decision.needs_clarification or not decision.service_id:
        return AssistantResponse(intent="unknown", components=[Component(type="assistant_message", id="message_1",
            data={"text": "Which service do you need: passport, TIN, birth certificate, or pension?"})])
    try:
        service = invoke("get_service", "navigator", {"service_id": decision.service_id})
    except ToolRejected:
        return AssistantResponse(intent="unknown", components=[Component(type="assistant_message", id="message_1",
            data={"text": "I could not identify a supported practice service."})])
    return AssistantResponse(intent="start_application", service_id=service.id, screen="service_detail", components=[
        Component(type="assistant_message", id="message_1", data={"text": "This is a practice service. Your application has not been started or submitted."}),
        Component(type="service_card", id="service_1", data={"service_id": service.id,
            "name": service.name, "official_url": service.official_url, "demo": True}),
    ])
