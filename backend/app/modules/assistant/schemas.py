from typing import Literal

from pydantic import BaseModel, Field

Locale = Literal["si", "ta", "en"]
Intent = Literal["start_application", "service_information", "unknown"]


class AssistantRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    locale: Locale = "si"
    conversation_id: str | None = Field(default=None, max_length=100)
    application_id: str | None = Field(default=None, max_length=100)


class ModelDecision(BaseModel):
    intent: Intent
    service_id: str | None = None
    reply: str = Field(max_length=1000)


class Component(BaseModel):
    type: Literal["assistant_message", "service_card", "error_panel"]
    id: str
    data: dict[str, str | bool]


class AssistantResponse(BaseModel):
    schema_version: Literal[1] = 1
    intent: Intent
    service_id: str | None = None
    screen: Literal["assistant", "service_detail"] = "assistant"
    application_id: str | None = None
    components: list[Component]
