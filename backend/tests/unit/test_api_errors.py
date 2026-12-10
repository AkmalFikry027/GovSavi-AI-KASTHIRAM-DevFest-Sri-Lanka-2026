"""Tests for the centralized privacy-preserving API error contract."""

from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import Settings
from app.core.exceptions import (
    APIErrorResponse,
    AuthenticationRequiredError,
    ErrorCode,
    InvalidRequestError,
    PayloadTooLargeError,
    PermissionDeniedError,
    RateLimitExceededError,
    ResourceConflictError,
    ResourceNotFoundError,
    ServiceUnavailableError,
)
from app.core.security import Operation, OperationDeniedError, SafetyPolicy
from app.main import create_app

INTERNAL_VALUE = "synthetic-sensitive-value"


def _client_for_exception(exception: Exception) -> TestClient:
    application = create_app()

    @application.get("/__test/error")
    def raise_error() -> None:
        raise exception

    return TestClient(application, raise_server_exceptions=False)


def test_typed_application_exceptions_use_standard_safe_response() -> None:
    exceptions = (
        (InvalidRequestError(INTERNAL_VALUE), 400, ErrorCode.INVALID_REQUEST),
        (AuthenticationRequiredError(INTERNAL_VALUE), 401, ErrorCode.AUTHENTICATION_REQUIRED),
        (PermissionDeniedError(INTERNAL_VALUE), 403, ErrorCode.PERMISSION_DENIED),
        (ResourceNotFoundError(INTERNAL_VALUE), 404, ErrorCode.RESOURCE_NOT_FOUND),
        (ResourceConflictError(INTERNAL_VALUE), 409, ErrorCode.RESOURCE_CONFLICT),
        (PayloadTooLargeError(INTERNAL_VALUE), 413, ErrorCode.PAYLOAD_TOO_LARGE),
        (
            RateLimitExceededError(INTERNAL_VALUE, retry_after_seconds=45),
            429,
            ErrorCode.RATE_LIMIT_EXCEEDED,
        ),
        (ServiceUnavailableError(INTERNAL_VALUE), 503, ErrorCode.SERVICE_UNAVAILABLE),
    )

    for exception, status_code, error_code in exceptions:
        response = _client_for_exception(exception).get("/__test/error")
        payload = APIErrorResponse.model_validate(response.json())

        assert response.status_code == status_code
        assert payload.error.code is error_code
        assert payload.error.message == exception.public_message
        assert payload.error.details == []
        assert INTERNAL_VALUE not in response.text


def test_application_exceptions_preserve_authentication_and_retry_headers() -> None:
    auth_response = _client_for_exception(AuthenticationRequiredError()).get("/__test/error")
    rate_limit_response = _client_for_exception(RateLimitExceededError(retry_after_seconds=30)).get(
        "/__test/error"
    )

    assert auth_response.headers["www-authenticate"] == "Bearer"
    assert rate_limit_response.headers["retry-after"] == "30"


def test_safety_policy_denial_maps_to_forbidden_with_stable_code() -> None:
    policy = SafetyPolicy(Settings(_env_file=None))
    decision = policy.evaluate(Operation.REAL_GOVERNMENT_SUBMISSION)
    response = _client_for_exception(OperationDeniedError(decision)).get("/__test/error")
    payload = APIErrorResponse.model_validate(response.json())

    assert response.status_code == 403
    assert payload.error.code is ErrorCode.SAFETY_POLICY_DENIED
    assert payload.error.details[0].code == "real_government_submission_prohibited"
    assert INTERNAL_VALUE not in response.text


def test_fastapi_and_starlette_http_errors_keep_status_and_safe_headers() -> None:
    fastapi_error = HTTPException(
        status_code=429,
        detail=INTERNAL_VALUE,
        headers={"Retry-After": "60", "X-Internal-Token": INTERNAL_VALUE},
    )
    starlette_error = StarletteHTTPException(
        status_code=401,
        detail=INTERNAL_VALUE,
        headers={"WWW-Authenticate": "Bearer"},
    )
    rate_response = _client_for_exception(fastapi_error).get("/__test/error")
    auth_response = _client_for_exception(starlette_error).get("/__test/error")

    assert rate_response.status_code == 429
    assert rate_response.headers["retry-after"] == "60"
    assert "x-internal-token" not in rate_response.headers
    assert INTERNAL_VALUE not in rate_response.text
    assert auth_response.status_code == 401
    assert auth_response.headers["www-authenticate"] == "Bearer"


class ValidationProbe(BaseModel):
    password: str
    count: int


def test_request_validation_response_does_not_expose_submitted_values() -> None:
    application = create_app()

    @application.post("/__test/validation")
    def validation_route(payload: ValidationProbe) -> dict[str, int]:
        return {"count": payload.count}

    response = TestClient(application).post(
        "/__test/validation",
        json={"password": INTERNAL_VALUE, "count": INTERNAL_VALUE},
    )
    payload = APIErrorResponse.model_validate(response.json())

    assert response.status_code == 422
    assert payload.error.code is ErrorCode.INVALID_REQUEST
    assert {detail.code for detail in payload.error.details} == {"INVALID_TYPE"}
    assert all(detail.location[0] == "body" for detail in payload.error.details)
    assert INTERNAL_VALUE not in response.text
    assert "input" not in response.text
    assert "msg" not in response.text


def test_unknown_route_returns_standard_not_found_error() -> None:
    response = TestClient(create_app()).get("/route-that-does-not-exist")
    payload = APIErrorResponse.model_validate(response.json())

    assert response.status_code == 404
    assert payload.error.code is ErrorCode.RESOURCE_NOT_FOUND
    assert payload.error.details == []


def test_unsupported_method_preserves_allow_header() -> None:
    response = TestClient(create_app()).post("/api/v1/health")
    payload = APIErrorResponse.model_validate(response.json())

    assert response.status_code == 405
    assert payload.error.code is ErrorCode.METHOD_NOT_ALLOWED
    assert "GET" in response.headers["allow"]


def test_unexpected_exception_returns_generic_internal_error() -> None:
    secret_message = "Internal /private/path: synthetic-secret"
    response = _client_for_exception(RuntimeError(secret_message)).get("/__test/error")
    payload = APIErrorResponse.model_validate(response.json())

    assert response.status_code == 500
    assert payload.error.code is ErrorCode.INTERNAL_ERROR
    assert payload.error.message == "An unexpected error occurred."
    assert payload.error.details == []
    assert secret_message not in response.text
    assert "Traceback" not in response.text


def test_create_app_returns_independent_instances_and_health_contract() -> None:
    first_application = create_app()
    second_application = create_app()
    response = TestClient(first_application).get("/api/v1/health")

    assert first_application is not second_application
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "GovSavi",
        "version": "0.1.0",
    }
