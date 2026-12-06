"""Public application error types and response schemas."""

from app.core.exceptions.codes import ErrorCode, ValidationDetailCode
from app.core.exceptions.exceptions import (
    ApplicationException,
    AuthenticationRequiredError,
    InvalidRequestError,
    PayloadTooLargeError,
    PermissionDeniedError,
    RateLimitExceededError,
    ResourceConflictError,
    ResourceNotFoundError,
    ServiceUnavailableError,
)
from app.core.exceptions.handlers import register_exception_handlers
from app.core.exceptions.schemas import APIError, APIErrorDetail, APIErrorResponse

__all__ = [
    "APIError",
    "APIErrorDetail",
    "APIErrorResponse",
    "ApplicationException",
    "AuthenticationRequiredError",
    "ErrorCode",
    "InvalidRequestError",
    "PayloadTooLargeError",
    "PermissionDeniedError",
    "RateLimitExceededError",
    "ResourceConflictError",
    "ResourceNotFoundError",
    "ServiceUnavailableError",
    "ValidationDetailCode",
    "register_exception_handlers",
]
