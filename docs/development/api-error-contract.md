# API Error Contract

## Response Shape

Backend API errors use one typed JSON envelope:

```json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "The request is invalid.",
    "details": [
      {
        "location": ["body", "field"],
        "code": "INVALID_TYPE"
      }
    ]
  },
  "request_id": "3f75bbfd-4961-4d7b-b2ea-a80c5fdd0f78"
}
```

The server generates a UUID request ID for each HTTP request and returns it
both in the `X-Request-ID` response header and, for errors, as the top-level
`request_id`. Client-supplied request IDs are ignored. Successful response
bodies, including the health response, are unchanged.

`error.code` is a stable machine-readable code and is independent of
localization. `error.message` is a safe human-readable default. Validation
details contain only a sanitized request location and a stable detail code;
they never include the submitted value or Pydantic's raw error message.
Unrecognized field names are represented as `"field"` to avoid echoing
attacker-controlled keys.

## Error Codes and HTTP Statuses

| HTTP status | Error code | Meaning |
|---|---|---|
| 400 | `INVALID_REQUEST` | The request is invalid |
| 401 | `AUTHENTICATION_REQUIRED` | Authentication is required |
| 403 | `PERMISSION_DENIED` | The caller lacks permission |
| 403 | `SAFETY_POLICY_DENIED` | The prototype safety policy denied the operation |
| 404 | `RESOURCE_NOT_FOUND` | The requested resource or route was not found |
| 405 | `METHOD_NOT_ALLOWED` | The HTTP method is not supported |
| 409 | `RESOURCE_CONFLICT` | The request conflicts with resource state |
| 413 | `PAYLOAD_TOO_LARGE` | The request payload is too large |
| 422 | `INVALID_REQUEST` | Request schema validation failed |
| 429 | `RATE_LIMIT_EXCEEDED` | The request limit was exceeded |
| 503 | `SERVICE_UNAVAILABLE` | The service is temporarily unavailable |
| 4xx not otherwise mapped | `HTTP_ERROR` | A request error without a more specific contract |
| 5xx | `INTERNAL_ERROR` | An unexpected or internal service error |

Validation detail codes are `REQUIRED_FIELD`, `INVALID_TYPE`, `OUT_OF_RANGE`,
`UNSUPPORTED_VALUE`, `INVALID_FORMAT`, and `INVALID_VALUE`. Safety policy
denials use `SAFETY_POLICY_DENIED`; a detail carries the stable underlying
policy reason code.

Framework HTTP status codes are preserved. The handlers retain applicable
`Allow`, `WWW-Authenticate`, and `Retry-After` headers while excluding other
exception-provided headers. Typed authentication errors provide a Bearer
challenge; typed rate-limit errors may provide a `Retry-After` value.

## Privacy and Error Handling

Handlers use fixed public messages for typed and framework errors. They do not
serialize exception details, request bodies, Pydantic inputs, internal
exception messages, or stack traces. Validation locations are sanitized.
Unexpected exceptions return a generic `INTERNAL_ERROR` response. Request IDs
are operational correlation metadata only and are not an authentication
credential or a security audit trail.

Do not place credentials, tokens, citizen identifiers, document content, or
other sensitive values in a user-visible error message. Machine codes, not
English message text, should drive frontend behavior.

## Future Flutter Integration

Flutter clients should parse `error.code` and optionally `error.details`, then
map known codes to localized Sinhala, Tamil, or English messages. Treat an
unknown code as a generic error, and do not display or log raw server
diagnostics.

For example, the frontend can map `AUTHENTICATION_REQUIRED` to a localized
sign-in prompt and `SERVICE_UNAVAILABLE` to a retry message. The backend
message is a safe fallback, not a localization key.

## Implementation Scope and Limitations

Centralized handlers are registered by the FastAPI application factory for
typed application exceptions, safety-policy denials, FastAPI/Starlette HTTP
exceptions, request validation errors, and unexpected exceptions. Unknown
routes remain 404, unsupported methods remain 405, request validation remains
422, and safety denials return 403.

The exception types are foundations only. Authentication, authorization,
resource ownership checks, rate limiting, upload processing, and service
availability checks are not implemented. Structured operational logging and
request correlation are implemented separately in
[`structured-logging.md`](./structured-logging.md). Future endpoints must
continue to perform security checks independently of this response-handling
contract.
