# Backend Local Startup Guide

> **Implementation Status:** **Minimal Local Foundation Only.** This stage provides the FastAPI entry point, versioned `/api/v1` router, and basic `/api/v1/health` liveness endpoint. It is **not production-ready** and does not yet implement runtime configuration loading, authentication, Firestore access, Firebase integration, Gemini AI integration, or citizen business workflows.

## 1. Foundation Overview

- **Purpose:** Establish a clean, testable FastAPI modular-monolith entry point without requiring cloud credentials, network access, or external services at import or startup time.
- **Application Entry Point:** [`backend/app/main.py`](../../backend/app/main.py) exports the ASGI application `app = create_app()`.
- **Application Factory:** `create_app() -> FastAPI` constructs an independent `FastAPI` instance with title `GovSavi API`, description `Backend API for the GovSavi government service navigation platform.`, and version `0.1.0` (defined in [`backend/app/metadata.py`](../../backend/app/metadata.py)).
- **Versioned API Routing:** [`backend/app/api/v1/router.py`](../../backend/app/api/v1/router.py) aggregates v1 endpoint routers and is mounted by `create_app()` under `/api/v1`.
- **Health Endpoint:** [`backend/app/api/v1/health.py`](../../backend/app/api/v1/health.py) exposes `GET /api/v1/health`, returning HTTP `200 OK` with the typed `HealthResponse` payload:

```json
{
  "status": "ok",
  "service": "GovSavi",
  "version": "0.1.0"
}
```

> **Liveness Scope:** `GET /api/v1/health` verifies application process liveness only. It does not check databases, Firebase Authentication, Gemini, or external integrations, and no readiness endpoint is implemented yet.

## 2. Local Development Startup (macOS and Linux)

Run from the repository root (`GovSavi/`) using localhost binding (`127.0.0.1`) only:

```bash
cd backend
source .venv/bin/activate
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Once started, the following local URLs are available:

- Health endpoint: `http://127.0.0.1:8000/api/v1/health`
- Interactive Swagger UI (local development only): `http://127.0.0.1:8000/docs`
- OpenAPI schema: `http://127.0.0.1:8000/openapi.json`

Verify the health endpoint from another terminal:

```bash
curl -i http://127.0.0.1:8000/api/v1/health
```

## 3. Stopping the Development Server

Press `Ctrl+C` in the terminal running `uvicorn` to stop the local server cleanly.

## 4. Automated Verification Commands

From `backend/` with `.venv` activated:

```bash
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m mypy app
```

## 5. Current Limitations and Planned Step 10 Work

- **No authentication or business logic yet:** Citizen accounts, identity verification, document handling, AI assistance, and submissions are not implemented.
- **Static local metadata:** `API_V1_PREFIX`, service name, and application metadata are currently defined as static constants in `backend/app/metadata.py`.
- **Local OpenAPI docs:** FastAPI `/docs` and `/openapi.json` remain enabled for local development convenience.
- **Planned in Step 10 (Runtime Configuration):** `backend/app/core/config/` will introduce typed `pydantic-settings` configuration loading, environment isolation checks (fail-closed in production, emulator rejection in production), CORS/trusted-host configuration, and production documentation exposure policy.
