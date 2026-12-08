"""Compatibility export for assistant's typed internal schemas."""

from app.modules.assistant.models import AssistantRequest, AssistantResponse

__all__ = ["AssistantRequest", "AssistantResponse"]
