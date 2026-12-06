"""Typed JSON API error response schemas."""

from pydantic import BaseModel, ConfigDict, Field

from app.core.exceptions.codes import ErrorCode


class APIErrorDetail(BaseModel):
    """Safe validation or policy detail; deliberately contains no submitted value."""

    model_config = ConfigDict(extra="forbid")

    location: list[str | int] = Field(default_factory=list)
    code: str


class APIError(BaseModel):
    """The error object in the standard API response envelope."""

    model_config = ConfigDict(extra="forbid")

    code: ErrorCode
    message: str
    details: list[APIErrorDetail] = Field(default_factory=list)


class APIErrorResponse(BaseModel):
    """Standard top-level JSON error response."""

    model_config = ConfigDict(extra="forbid")

    error: APIError
    request_id: str | None = None
