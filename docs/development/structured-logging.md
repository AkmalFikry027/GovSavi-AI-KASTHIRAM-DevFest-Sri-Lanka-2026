# Structured Logging and Request Correlation

## Logging Schema

The backend uses Python's standard-library logging to emit one JSON completion
event for each HTTP request. The application logger is configured from the validated `APP_NAME`, `APP_ENV`,
and `LOG_LEVEL` settings. Each app configuration uses an isolated named logger;
configuration does not call `basicConfig`, replace root handlers, or change
global logging levels.

```json
{
  "timestamp": "2026-03-08T12:34:56.789Z",
  "level": "INFO",
  "application": "GovSavi",
  "environment": "development",
  "event": "http_request_completed",
  "request_id": "3f75bbfd-4961-4d7b-b2ea-a80c5fdd0f78",
  "http_method": "GET",
  "route_template": "/api/v1/services/{service_id}",
  "status_code": 200,
  "duration_ms": 3.125
}
```

Only the fields shown above are serialized. Request methods outside the
standard allowlist become `OTHER`; a route that cannot be safely identified
uses `<unmatched>`. Durations use a monotonic clock. The logger does not
serialize arbitrary messages, exception details, or stack traces.

## Request ID Lifecycle

- The ASGI middleware generates a new UUID for every HTTP request.
- It ignores any incoming `X-Request-ID`, stores its own ID in request state
  and an async `ContextVar`, and returns it in the `X-Request-ID` response
  header.
- Error responses also include the same ID in their top-level `request_id`
  field. Successful response bodies are not changed.
- The context is reset after each request to prevent reuse across concurrent
  requests. Async tasks created during a request inherit Python context; task
  lifecycle management remains the responsibility of the calling code.
- The ID is for operational correlation only. It grants no access and is not
  a complete or persistent security audit record.

## Privacy Controls

The application completion event logs only an allowlist of operational
metadata. It never logs request or response bodies, raw URL paths, query
strings, cookies, authorization headers, contact information, identity
numbers, document contents, AI prompts, credentials, or exception messages.
Full matched route templates, including the mounted API prefix, not raw request
paths, are used for matched routes.

Uvicorn's default access formatter includes the client address and raw request
line. The application suppresses those unstructured access records; the
allowlisted JSON request-completion event provides the safe method, route
template, status, duration, and request ID instead. The filter leaves
Uvicorn's handlers and formatters in place. Ordinary uncaught request
exceptions are converted to the generic API 500 response within the
correlation middleware, so their messages and tracebacks are not sent to
Uvicorn's error logger.

## Flutter Integration

Flutter may record the response's `X-Request-ID` when reporting a support
problem, provided its own privacy policy permits it. The ID is not a token;
clients must not use it to authenticate, authorize, or retrieve citizen data.
Error code and localized UI behavior remain governed by the
[API error contract](./api-error-contract.md).

## Server Configuration and Limitations

Local Uvicorn and the container runtime use Uvicorn's standard process-level
logging configuration. The application suppresses default access log records
when its factory is loaded. A custom server logging configuration
that replaces the `uvicorn.access` logger after application initialization
may bypass that filter and must be reviewed before deployment.

Failures after response headers have been sent, startup/shutdown failures,
and failures inside the logging/server runtime itself can still be handled by
Uvicorn's process-level error logger. Such errors may include traceback
information; deployment operators must restrict access and retention for
those logs. The backend does not implement external monitoring, persistent
audit storage, or a complete security audit trail. Do not configure production
logging to capture raw HTTP traffic or sensitive request data.
