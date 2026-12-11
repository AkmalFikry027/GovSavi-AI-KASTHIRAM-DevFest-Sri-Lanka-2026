"""Centralized, privacy-preserving FastAPI exception handlers."""

from collections.abc import Mapping, Sequence
from uuid import UUID

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions.codes import ErrorCode, ValidationDetailCode
from app.core.exceptions.exceptions import ApplicationException
from app.core.exceptions.schemas import APIError, APIErrorDetail, APIErrorResponse
from app.core.security import OperationDeniedError

_PRESERVED_HEADERS = frozenset({"allow", "www-authenticate", "retry-after"})
_REQUEST_LOCATIONS = frozenset({"body", "query", "path", "header", "cookie"})
_VALIDATION_CODES = {
    "missing": ValidationDetailCode.REQUIRED_FIELD,
    "int_parsing": ValidationDetailCode.INVALID_TYPE,
    "float_parsing": ValidationDetailCode.INVALID_TYPE,
    "bool_parsing": ValidationDetailCode.INVALID_TYPE,
    "string_type": ValidationDetailCode.INVALID_TYPE,
    "int_type": ValidationDetailCode.INVALID_TYPE,
    "float_type": ValidationDetailCode.INVALID_TYPE,
    "bool_type": ValidationDetailCode.INVALID_TYPE,
    "list_type": ValidationDetailCode.INVALID_TYPE,
    "dict_type": ValidationDetailCode.INVALID_TYPE,
    "greater_than": ValidationDetailCode.OUT_OF_RANGE,
    "greater_than_equal": ValidationDetailCode.OUT_OF_RANGE,
    "less_than": ValidationDetailCode.OUT_OF_RANGE,
    "less_than_equal": ValidationDetailCode.OUT_OF_RANGE,
    "literal_error": ValidationDetailCode.UNSUPPORTED_VALUE,
    "enum": ValidationDetailCode.UNSUPPORTED_VALUE,
    "string_pattern_mismatch": ValidationDetailCode.INVALID_FORMAT,
}
_HTTP_ERROR_RESPONSES = {
    400: (ErrorCode.INVALID_REQUEST, "The request is invalid."),
    401: (ErrorCode.AUTHENTICATION_REQUIRED, "Authentication is required."),
    403: (ErrorCode.PERMISSION_DENIED, "You do not have permission to perform this action."),
    404: (ErrorCode.RESOURCE_NOT_FOUND, "The requested resource was not found."),
    405: (ErrorCode.METHOD_NOT_ALLOWED, "The HTTP method is not allowed for this resource."),
    409: (ErrorCode.RESOURCE_CONFLICT, "The request conflicts with the current resource state."),
    413: (ErrorCode.PAYLOAD_TOO_LARGE, "The request payload is too large."),
    422: (ErrorCode.INVALID_REQUEST, "The request is invalid."),
    429: (ErrorCode.RATE_LIMIT_EXCEEDED, "Too many requests. Please retry later."),
    503: (ErrorCode.SERVICE_UNAVAILABLE, "The service is temporarily unavailable."),
}
_INTERNAL_ERROR = (ErrorCode.INTERNAL_ERROR, "An unexpected error occurred.")


def register_exception_handlers(application: FastAPI) -> None:
    """Register secure API error handlers on an application instance."""
    application.add_exception_handler(ApplicationException, handle_application_exception)
    application.add_exception_handler(OperationDeniedError, handle_safety_policy_denial)
    application.add_exception_handler(StarletteHTTPException, handle_http_exception)
    application.add_exception_handler(RequestValidationError, handle_request_validation_error)
    application.add_exception_handler(Exception, handle_unexpected_exception)


async def handle_application_exception(
    request: Request,
    exception: Exception,
) -> JSONResponse:
    if isinstance(exception, ApplicationException):
        return _error_response(
            status_code=exception.status_code,
            code=exception.error_code,
            message=exception.public_message,
            headers=exception.headers,
            request_id=_request_id(request),
        )
    return _internal_error_response(request)


async def handle_safety_policy_denial(
    request: Request,
    exception: Exception,
) -> JSONResponse:
    if not isinstance(exception, OperationDeniedError):
        return _internal_error_response(request)
    detail = APIErrorDetail(
        code=exception.decision.reason_code.value,
    )
    return _error_response(
        status_code=403,
        code=ErrorCode.SAFETY_POLICY_DENIED,
        message="This operation is not permitted by the prototype safety policy.",
        details=[detail],
        request_id=_request_id(request),
    )


async def handle_http_exception(
    request: Request,
    exception: Exception,
) -> JSONResponse:
    if not isinstance(exception, StarletteHTTPException):
        return _internal_error_response(request)
    if exception.status_code >= 500:
        code, message = _INTERNAL_ERROR
    else:
        code, message = _HTTP_ERROR_RESPONSES.get(
            exception.status_code,
            (ErrorCode.HTTP_ERROR, "The request could not be completed."),
        )
    return _error_response(
        status_code=exception.status_code,
        code=code,
        message=message,
        headers=exception.headers,
        request_id=_request_id(request),
    )


async def handle_request_validation_error(
    request: Request,
    exception: Exception,
) -> JSONResponse:
    if not isinstance(exception, RequestValidationError):
        return _internal_error_response(request)
    details = [
        APIErrorDetail(
            location=_safe_validation_location(error.get("loc", ())),
            code=_validation_detail_code(error.get("type", "")),
        )
        for error in exception.errors()
    ]
    return _error_response(
        status_code=422,
        code=ErrorCode.INVALID_REQUEST,
        message="The request is invalid.",
        details=details,
        request_id=_request_id(request),
    )


async def handle_unexpected_exception(
    request: Request,
    _exception: Exception,
) -> JSONResponse:
    return _internal_error_response(request)


def _internal_error_response(request: Request | None = None) -> JSONResponse:
    return _error_response(
        status_code=500,
        code=ErrorCode.INTERNAL_ERROR,
        message=_INTERNAL_ERROR[1],
        request_id=_request_id(request) if request is not None else None,
    )


def _error_response(
    *,
    status_code: int,
    code: ErrorCode,
    message: str,
    details: list[APIErrorDetail] | None = None,
    headers: Mapping[str, str] | None = None,
    request_id: str | None = None,
) -> JSONResponse:
    response = APIErrorResponse(
        error=APIError(
            code=code,
            message=message,
            details=details or [],
        ),
        request_id=request_id,
    )
    response_headers = _safe_headers(headers)
    if request_id is not None:
        response_headers["X-Request-ID"] = request_id
    return JSONResponse(
        status_code=status_code,
        content=response.model_dump(mode="json", exclude_none=True),
        headers=response_headers,
    )


def _request_id(request: Request) -> str | None:
    request_id = request.scope.get("state", {}).get("request_id")
    if not isinstance(request_id, str):
        return None
    try:
        return str(UUID(request_id))
    except ValueError:
        return None


def _safe_headers(headers: Mapping[str, str] | None) -> dict[str, str]:
    if headers is None:
        return {}
    return {
        name: value
        for name, value in headers.items()
        if name.lower() in _PRESERVED_HEADERS and "\r" not in value and "\n" not in value
    }


def _safe_validation_location(location: Sequence[object]) -> list[str | int]:
    safe_location: list[str | int] = []
    for index, part in enumerate(location[:8]):
        if index == 0 and isinstance(part, str) and part in _REQUEST_LOCATIONS:
            safe_location.append(part)
        elif isinstance(part, int) and part >= 0:
            safe_location.append(part)
        else:
            safe_location.append("field")
    return safe_location


def _validation_detail_code(error_type: str) -> str:
    if error_type in _VALIDATION_CODES:
        return _VALIDATION_CODES[error_type].value
    if error_type.endswith("_pattern_mismatch"):
        return ValidationDetailCode.INVALID_FORMAT.value
    return ValidationDetailCode.INVALID_VALUE.value
