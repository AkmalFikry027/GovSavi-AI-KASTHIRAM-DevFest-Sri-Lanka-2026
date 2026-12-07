"""Only trusted server code may invoke these read-only tools."""
from dataclasses import dataclass
from typing import Any, Callable

from pydantic import BaseModel, ConfigDict

from app.modules.catalog.service import Service, get_service


class ToolRejected(Exception):
    pass


class ServiceArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    service_id: str


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    agent: str
    input_schema: type[BaseModel]
    handler: Callable[[Any], Service | None]
    mutation: bool = False
    authentication_required: bool = False


REGISTRY = {
    "get_service": ToolDefinition("get_service", "navigator", ServiceArgs,
        lambda args: get_service(args.service_id)),
    "get_approved_link": ToolDefinition("get_approved_link", "support", ServiceArgs,
        lambda args: get_service(args.service_id)),
}


def invoke(name: str, agent: str, arguments: dict[str, Any]) -> Service:
    tool = REGISTRY.get(name)
    if tool is None or tool.agent != agent or tool.mutation:
        raise ToolRejected("Tool is not permitted")
    try:
        args = tool.input_schema.model_validate(arguments)
    except Exception as exc:
        raise ToolRejected("Invalid tool arguments") from exc
    result = tool.handler(args)
    if result is None:
        raise ToolRejected("Unknown service")
    return result
