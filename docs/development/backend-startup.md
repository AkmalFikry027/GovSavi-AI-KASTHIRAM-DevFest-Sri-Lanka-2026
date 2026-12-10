# Backend Local Startup Guide

> **Implementation Status:** **Local Foundation with Typed Settings, Safe API Errors, Structured Request Logging, and Lazy Cloud Client Providers.** The FastAPI entry point, versioned API router, liveness endpoint, validated Pydantic Settings, centralized error handlers, request correlation, and Firebase/Firestore/Gemini client providers are implemented. Settings load environment variables and an optional local `.env`, and reject unsafe production configuration. Application startup does not initialize cloud clients. The backend is **not production-ready** and does not implement authentication, Firestore operations, Gemini generation, or citizen business workflows.

## 1. Foundation Overview

- **Purpose:** Establish a clean, testable FastAPI modular-monolith entry point without requiring cloud credentials, network access, or external services at import or startup time.
- **Application Entry Point:** [`backend/app/main.py`](../../backend/app/main.py) exports the ASGI application `app = create_app()`.
- **Application Factory:** `create_app() -> FastAPI` constructs an independent `FastAPI` instance using cached settings from [`backend/app/core/config/`](../../backend/app/core/config/). Default title, description, and version remain `GovSavi API`, `Backend API for the GovSavi government service navigation platform.`, and `0.1.0`.
- **Versioned API Routing:** [`backend/app/api/v1/router.py`](../../backend/app/api/v1/router.py) aggregates v1 endpoint routers and is mounted under the configured API prefix (default `/api/v1`).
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

## 5. Current Limitations

- **No authentication or business logic yet:** Citizen accounts, identity verification, document handling, AI assistance, and submissions are not implemented.
- **Validation is not runtime security enforcement:** Settings reject unsafe configuration, but CORS/trusted-host middleware, upload enforcement, and real integration workflows are not implemented. Structured logging and request correlation are documented in [`structured-logging.md`](./structured-logging.md); they are not a persistent audit trail.
- **Local OpenAPI docs:** FastAPI `/docs` and `/openapi.json` remain enabled for local development convenience.
- **Cloud client providers only:** Firebase Admin, Firestore, and Gemini clients are initialized lazily when a dependency is explicitly used and are closed at application shutdown where the SDK supports it. Local application startup and the health endpoint do not require credentials or contact those services. Authentication, Firestore operations, Gemini requests, and citizen workflows are not implemented.
