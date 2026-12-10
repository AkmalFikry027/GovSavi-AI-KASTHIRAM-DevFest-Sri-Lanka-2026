# Backend Runtime Foundation

## Status

Steps 10.1–10.7 establish the backend runtime foundation only. Configuration,
prototype safety decisions, error handling, structured request logging,
correlation IDs, and lazy Firebase/Firestore/Gemini provider foundations are
implemented. The default liveness endpoint is:

```text
GET /api/v1/health
```

It returns `200` with:

```json
{
  "status": "ok",
  "service": "GovSavi",
  "version": "0.1.0"
}
```

No authentication or authorization, citizen workflows, Firestore operations,
Gemini requests, identity verification, payments, or government submissions
are implemented. Startup, health checks, and this verification suite do not
contact external cloud services.

## Runtime Architecture

- [`app/core/config/`](../../backend/app/core/config/) validates typed
  environment settings and provides a cached `get_settings()` loader.
- [`app/core/security/safety_policy.py`](../../backend/app/core/security/safety_policy.py)
  classifies prototype operations. Real identity verification, government
  submission, payments, and unauthorized citizen data transfer are always
  denied. Simulated operations require demo mode. A policy decision does not
  authenticate or authorize a caller.
- [`app/core/exceptions/`](../../backend/app/core/exceptions/) maps application,
  safety, HTTP, validation, and unexpected errors to the safe JSON error
  contract. Error responses include `request_id`; the matching
  `X-Request-ID` header is server-generated.
- [`app/core/logging/structured.py`](../../backend/app/core/logging/structured.py)
  emits allowlisted JSON request-completion events. The request middleware
  [`app/middleware/request_id.py`](../../backend/app/middleware/request_id.py)
  generates a UUID, records a full matched route template where available,
  and resets its `ContextVar` after every request.
- [`app/main.py`](../../backend/app/main.py) creates independent FastAPI
  instances, binds each app to its validated settings and logger, and closes
  initialized Firestore and Gemini clients during lifespan shutdown. The
  optional `Settings` argument supports isolated application construction;
  ordinary startup uses cached settings.
- Firebase Admin, Firestore, and Gemini providers are app-scoped and lazy.
  Health checks do not request them. Firestore and Gemini clients are closed
  when the application shuts down; Firebase Admin application registrations
  are managed by its process-level registry.

## Configuration and Local Startup

Use Python 3.12 and the existing virtual environment. From the repository
root:

```bash
cd backend
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The optional `backend/.env` is loaded by Pydantic settings; never commit it or
put real credentials in [`backend/.env.example`](../../backend/.env.example).
Configuration validation is not cloud authentication, authorization, a
connectivity check, or proof of service availability.

Development and testing start without cloud credentials. Production settings
require explicit project IDs, explicit CORS origins and trusted hosts, demo
mode disabled, and an API-key or Vertex AI Gemini mode. Vertex AI mode requires
`GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION`; ADC or Cloud Run Workload
Identity is supported without requiring a service-account JSON key.

The installed Firebase and Firestore SDKs read emulator hosts from process
environment variables. Providers compare these values with validated settings
and never mutate process-wide environment. A value present only in `.env` is
not automatically exported for SDK use; a requested emulator provider fails
closed unless the process environment already matches. Do not change
`FIREBASE_AUTH_EMULATOR_HOST` or `FIRESTORE_EMULATOR_HOST` while the process is
running. Use one immutable emulator configuration per process; run applications
that need different emulator hosts in separate processes. Testing mode requires
explicit emulator settings for Firebase and Firestore and blocks Gemini client
creation. Emulator connection failures never retry against live cloud services.

## Cloud Provider Usage

Future services may request the app-scoped providers through their FastAPI
dependencies and call them only when needed. Use dependency overrides and
mock client factories in tests; do not instantiate SDK clients at module import,
application construction, or health-check time. Client creation alone does not
prove that a credential is valid, a project exists, IAM access is sufficient,
or a service is reachable.

Before any service performs a side effect, its owner must enforce the safety
policy and independently implement authentication, authorization, resource
ownership, consent, data minimization, validation, and output safety. A provider
dependency does not add these protections automatically.

## Safety, Privacy, and Logging Requirements

- Use synthetic data only in development, tests, and demonstrations.
- Never log credentials, identity numbers, contact information, document
  contents, request/response bodies, query strings, raw paths, or AI prompts
  containing citizen data.
- Preserve the standard API error contract; never return validation inputs,
  SDK messages, internal exceptions, paths, or stack traces to API callers.
- Label simulated results and never represent them as official approvals,
  successful real submissions, or verified identities.
- Treat request IDs as operational correlation metadata, not credentials or a
  persistent security audit trail.
- Future sensitive routes must explicitly enforce safety, authentication, and
  authorization before side effects.

Uvicorn access records containing the raw request line are filtered when the
application is initialized. A custom server logging configuration could
replace that filter. Errors after response headers are sent, application
startup/shutdown failures, and server/runtime failures can still reach
Uvicorn's process-level error logger, which may include tracebacks. Operators
must restrict access and retention for those logs. Structured operational
logging is not a complete security audit trail.

## Verification Commands

Run from the repository root, using the project virtual environment explicitly:

```bash
cd backend
.venv/bin/pytest
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy app
.venv/bin/python -m pip check
cd ..
bash scripts/validate_scaffold.sh
docker compose config --quiet
git diff --check
git status --short
git diff --cached --name-status
```

`docker compose config --quiet` validates Compose configuration only; it does
not build or start containers.

## Known Limitations and Readiness

- The backend is a competition prototype foundation, not a production-ready
  citizen service. Authentication, authorization, Firestore schemas and
  repositories, Gemini generation, identity verification, government
  integration, payments, audit storage, and CORS/trusted-host middleware remain
  unimplemented.
- Firebase Admin reads its Auth emulator environment setting at operation
  time. Providers detect mismatches when obtaining the app, but cannot protect
  against unrelated code changing process environment after that check. Keep
  emulator settings immutable and use separate processes for separate targets.
- Application Default Credentials and client construction do not establish
  that an external service is reachable or safe to use.
- The recorded Trixie container review still has a security blocker: 47 OS HIGH
  findings have no reported fixed version, and a Python `setuptools` HIGH
  finding has an unresolved SBOM attribution discrepancy. The GitHub CI
  security workflow has not yet been run. See
  [Container Security](../security/container-security.md); no rebuild, scan,
  suppression, or risk acceptance is part of this runtime foundation.
- Windows verification remains deferred. Native AMD64 and native Linux host
  workflows also remain unverified; local AMD64 testing used emulation on
  Apple Silicon. See [Cross-Platform Setup](./cross-platform-setup.md).
- Production deployment is blocked pending owner disposition of the container
  findings, resolution of the setuptools discrepancy, a successful CI security
  gate, a reviewed Cloud Run configuration and least-privilege service
  identity, and production privacy, authorization, operational, and monitoring
  controls.

## Guidance for Future Feature Developers

1. Keep handlers thin and place behavior in the owning domain module.
2. Obtain settings and providers through dependency injection; keep cloud
   initialization lazy and mock it in tests.
3. Enforce the runtime safety policy before side effects. Do not rely on demo
   mode for authentication or authorization.
4. Add focused unit, integration, security, and privacy tests using synthetic
   data. Tests must not use production credentials or networked cloud services.
5. Preserve the health response, error envelope, request ID header, and
   multilingual/accessibility requirements.
6. Document significant architecture decisions and unresolved security risks.
   Do not modify container gates, lockfiles, or deployment controls without
   explicit review.
