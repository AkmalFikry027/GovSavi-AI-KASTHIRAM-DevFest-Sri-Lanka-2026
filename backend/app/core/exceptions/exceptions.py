"""Typed application exceptions with fixed public status and error codes."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import ClassVar

from app.core.exceptions.codes import ErrorCode


class ApplicationException(Exception):
    """Base exception whose internal detail is never returned by API handlers."""

    status_code: ClassVar[int]
    error_code: ClassVar[ErrorCode]
    public_message: ClassVar[str]
    headers: Mapping[str, str]

    def __init__(self, internal_message: str | None = None) -> None:
        self.headers = MappingProxyType({})
        super().__init__(internal_message or self.public_message)


class InvalidRequestError(ApplicationException):
    status_code = 400
    error_code = ErrorCode.INVALID_REQUEST
    public_message = "The request is invalid."


class AuthenticationRequiredError(ApplicationException):
    status_code = 401
    error_code = ErrorCode.AUTHENTICATION_REQUIRED
    public_message = "Authentication is required."

    def __init__(self, internal_message: str | None = None) -> None:
        super().__init__(internal_message)
        self.headers = MappingProxyType({"WWW-Authenticate": "Bearer"})


class PermissionDeniedError(ApplicationException):
    status_code = 403
    error_code = ErrorCode.PERMISSION_DENIED
    public_message = "You do not have permission to perform this action."


class ResourceNotFoundError(ApplicationException):
    status_code = 404
    error_code = ErrorCode.RESOURCE_NOT_FOUND
    public_message = "The requested resource was not found."


class ResourceConflictError(ApplicationException):
    status_code = 409
    error_code = ErrorCode.RESOURCE_CONFLICT
    public_message = "The request conflicts with the current resource state."


class PayloadTooLargeError(ApplicationException):
    status_code = 413
    error_code = ErrorCode.PAYLOAD_TOO_LARGE
    public_message = "The request payload is too large."


class RateLimitExceededError(ApplicationException):
    status_code = 429
    error_code = ErrorCode.RATE_LIMIT_EXCEEDED
    public_message = "Too many requests. Please retry later."

    def __init__(
        self,
        internal_message: str | None = None,
        *,
        retry_after_seconds: int | None = None,
    ) -> None:
        if retry_after_seconds is not None and (
            isinstance(retry_after_seconds, bool) or retry_after_seconds < 0
        ):
            raise ValueError("retry_after_seconds must be a non-negative integer")
        super().__init__(internal_message)
        if retry_after_seconds is not None:
            self.headers = MappingProxyType({"Retry-After": str(retry_after_seconds)})


class ServiceUnavailableError(ApplicationException):
    status_code = 503
    error_code = ErrorCode.SERVICE_UNAVAILABLE
    public_message = "The service is temporarily unavailable."
