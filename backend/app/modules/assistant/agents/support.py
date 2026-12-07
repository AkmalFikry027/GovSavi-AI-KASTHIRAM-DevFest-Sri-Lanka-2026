from app.modules.assistant.schemas import AssistantResponse, Component, ModelDecision
from app.modules.assistant.tool_registry import ToolRejected, invoke


def support(decision: ModelDecision) -> AssistantResponse:
    if decision.service_id:
        try:
            service = invoke("get_approved_link", "support", {"service_id": decision.service_id})
            text = (f"{service.name} is a practice service. Check the official department website "
                "for current requirements.")
            return AssistantResponse(intent=decision.intent, service_id=service.id, components=[
                Component(type="assistant_message", id="message_1", data={"text": text}),
                Component(type="service_card", id="service_1", data={"service_id": service.id,
                    "name": service.name, "official_url": service.official_url, "demo": True}),
            ])
        except ToolRejected:
            pass
    return AssistantResponse(intent="unknown", components=[Component(type="assistant_message", id="message_1",
        data={"text": "I do not have reviewed information for that request yet. Please choose a supported practice service."})])
