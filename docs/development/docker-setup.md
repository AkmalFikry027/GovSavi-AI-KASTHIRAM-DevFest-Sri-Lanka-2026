# Docker Development Setup

> **Verification Status (2026-12-07):** All four owner-approved pip-removal verification images built locally through Docker Desktop on macOS Apple Silicon. ARM64 ran natively; AMD64 ran under emulation. Both development images passed 130 tests, Ruff, Mypy, `pip check` and `pip-audit`. Both runtimes passed functional checks and the unchanged vulnerability gate. This does not verify native AMD64, Windows, remote CI of the pending change or production deployment.

## 1. Prerequisites

- **Docker Desktop** (macOS or Windows with Linux containers / WSL 2 enabled) or **Docker Engine + Docker Compose v2+** (Linux).
- Verify Docker Engine and Compose availability before building:

```bash
docker --version
docker compose version
docker info
```

## 2. Build and Start with Docker Compose

Run all Compose commands from the repository root (`GovSavi/`), where `compose.yaml` is located:

```bash
docker compose up --build
```

Key behaviors of `compose.yaml`:
- Uses project name `govsavi` and service name `backend` (no global container names).
- Builds the `development` target from `backend/Dockerfile` using your host's native CPU architecture by default.
- Mounts `backend/app/`, `backend/tests/`, and `backend/pyproject.toml` into `/app/` so source edits trigger live reload without overwriting container-installed Python packages or mounting host `.venv/`.
- Publishes port `8000` to `127.0.0.1` (localhost) only.

Run detached in the background if preferred:

```bash
docker compose up --build -d
```

## 3. Verify Health Endpoint and Swagger UI

Once the container is running:

- **Health endpoint:** `http://127.0.0.1:8000/api/v1/health`
- **Swagger UI (local dev only):** `http://127.0.0.1:8000/docs`
- **OpenAPI schema:** `http://127.0.0.1:8000/openapi.json`

Verify the health response:

```bash
curl -i http://127.0.0.1:8000/api/v1/health
```

Expected payload (`HTTP 200 OK`):

```json
{
  "status": "ok",
  "service": "GovSavi",
  "version": "0.1.0"
}
```

## 4. Container Logs, Testing, Linting, and Type Checking

### View Logs

```bash
docker compose logs -f backend
```

### Run Automated Tests in Container

```bash
docker compose run --rm backend python -m pytest -q
```

### Run Ruff and Mypy in Container

```bash
docker compose run --rm backend python -m ruff check .
docker compose run --rm backend python -m ruff format --check .
docker compose run --rm backend python -m mypy app
docker compose run --rm backend python -m pip check
docker compose run --rm backend python -m pip_audit --strict --desc on
```

### Verify Architecture and Non-Root User

```bash
docker compose run --rm backend python -c "import os, platform; print('arch:', platform.machine(), 'uid:', os.getuid())"
```

## 5. Safe Shutdown (GovSavi Project Only)

Stop and remove only the `govsavi` Compose project containers and network:

```bash
docker compose down
```

> Do not run global Docker cleanup commands (such as system-wide prune commands) if other projects or containers share your Docker Desktop instance.

## 6. Troubleshooting

- **Port conflict (`8000` already in use):** Override the host port without editing `compose.yaml`:
  ```bash
  GOVSAVI_BACKEND_PORT=8001 docker compose up --build
  ```
  Then verify at `http://127.0.0.1:8001/api/v1/health`.
- **Missing Compose configuration (`no configuration file provided`):** Confirm your working directory is the `GovSavi/` repository root containing `compose.yaml`.
- **Docker daemon connectivity error (`Cannot connect to the Docker daemon`):** Ensure Docker Desktop (or the Linux `docker` service) is started and healthy before running Compose commands.

## 7. Current Limitations

- `GET /api/v1/health` reports process liveness only—not Firestore, Firebase Auth, or Gemini readiness.
- The Dockerfile uses the pinned Python 3.12.16 Debian Trixie base image and exact Debian security package versions; see [container security](../security/container-security.md).
- The runtime is pip-free after build-time installation and `pip check`; run pip/test/audit commands in the development target used by Compose. Both final runtime scans retain 47 unfixed OS HIGH findings; no findings were suppressed. The images are not declared production-ready.
- AMD64 was tested under emulation on Apple Silicon, not on native AMD64 hardware. Windows and native Linux host workflows remain unverified.
- Flutter mobile development remains a native host workflow outside the backend container.
