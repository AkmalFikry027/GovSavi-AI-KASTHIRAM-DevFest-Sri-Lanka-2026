from .agents.navigator import navigate
from .agents.support import support
from .providers.gemini import GeminiProvider
from .schemas import AssistantRequest, AssistantResponse, Component


async def respond(request: AssistantRequest, provider: GeminiProvider) -> AssistantResponse:
    decision = await provider.classify(request.message, request.locale)
    if decision.intent == "start_application":
        return navigate(decision)
    if decision.intent in {"service_information", "open_link", "help"}:
        return support(decision)
    if decision.intent == "resume_application":
        return AssistantResponse(intent="resume_application", components=[Component(type="assistant_message",
            id="message_1", data={"text": "Sign in to resume a saved practice application."})])
    return AssistantResponse(intent="unknown", components=[Component(type="assistant_message", id="message_1",
        data={"text": "Which practice service can I help you with?"})])
