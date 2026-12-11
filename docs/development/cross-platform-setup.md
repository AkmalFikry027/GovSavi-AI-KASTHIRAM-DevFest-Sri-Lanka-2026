# Cross-Platform Development Setup

> **Verification Status:**
> - **Tested (2026-12-06):** macOS Apple Silicon with native ARM64 containers and AMD64 containers under emulation; the optional native Python workflow uses Homebrew Python `3.12.5`.
> - **Not tested:** Native AMD64 hosts, Windows (PowerShell + WSL 2), and native Linux hosts. The GitHub Actions workflow is configured but has not yet been run on GitHub.

## 1. Choosing Docker vs. Native Python

GovSavi supports two backend development workflows from the repository root (`GovSavi/`):

1. **Docker Compose (`compose.yaml`) — Recommended for cross-platform parity:** Runs Python 3.12 and pinned Linux dependencies inside a container. You do **not** need Python 3.12 installed locally on your host machine to run, test, lint, or type-check the backend in Docker.
2. **Native Python Virtual Environment (`backend/.venv/`) — Optional local workflow:** Runs directly on your host OS Python 3.12 interpreter (see [Python Environment Setup](./python-environment.md)).

> **Note on Flutter:** Mobile development under `apps/mobile/` remains a native host workflow outside the backend container at this stage.

## 2. macOS Apple Silicon (ARM64)

- **Docker Compose (native ARM64 by default):**
  ```bash
  docker compose up --build
  docker compose run --rm backend python -m pytest -q
  docker compose down
  ```
- **Native Python 3.12 (tested with Homebrew `3.12.5`):**
  ```bash
  cd backend
  source .venv/bin/activate
  python -m pytest -q
  python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
  ```

## 3. AMD64 Execution on Apple Silicon — *Tested Under Emulation*

The AMD64 images were explicitly built and run with `--platform linux/amd64` using Docker Desktop emulation. This verifies the image for that emulated execution path; it is not native AMD64 host verification.

```bash
docker run --rm --pull=never --platform linux/amd64 govsavi-backend:p07-trixie-amd64-development python -m pytest -q
docker run --rm --pull=never --platform linux/amd64 govsavi-backend:p07-trixie-amd64-development python -m pip check
```

macOS Intel and native AMD64 host behavior remain unverified. On an AMD64 host, Docker Compose uses the host's native architecture by default:

```bash
docker compose up --build
docker compose run --rm backend python -m pytest -q
docker compose down
```

## 4. Windows (PowerShell + Docker Desktop + WSL 2) — *Proposed (Untested)*

Use **Docker Desktop for Windows** with the **WSL 2** Linux container backend enabled (native Windows containers are not supported). Keep the repository cloned with Git line endings managed by `.gitattributes`.

- **Docker Compose in Windows PowerShell (run from repository root `GovSavi\`):**
  ```powershell
  docker compose up --build
  ```
- **Override host port in PowerShell if port `8000` is busy:**
  ```powershell
  $env:GOVSAVI_BACKEND_PORT = "8001"
  docker compose up --build
  ```
- **Run tests & verify health in PowerShell:**
  ```powershell
  docker compose run --rm backend python -m pytest -q
  Invoke-RestMethod -Uri http://127.0.0.1:8000/api/v1/health
  docker compose down
  ```
  *(Note: In PowerShell, `curl` is an alias for `Invoke-WebRequest`; use `curl.exe -i http://127.0.0.1:8000/api/v1/health` if invoking curl directly.)*
- **Native Python 3.12 in PowerShell (optional):** Activate via `.\.venv\Scripts\Activate.ps1` inside `backend\`.

## 5. Native Linux Hosts — *Proposed (Untested)*

- **Docker Compose:**
  ```bash
  docker compose up --build
  docker compose run --rm backend python -m pytest -q
  docker compose down
  ```
- **Native Python 3.12:** Follow the `Linux` steps in [Python Environment Setup](./python-environment.md).

## 6. Line Endings & Multi-Architecture Notes

- `.gitattributes` enforces LF line endings for shell scripts, Python files, Dockerfiles, Compose/CI YAML, and TOML configurations across Windows, macOS, and Linux without modifying global Git settings.
- The pinned Trixie base supports ARM64 and AMD64; the corresponding images were built and tested locally. ARM64 ran natively on Apple Silicon, while AMD64 ran under emulation.
- GitHub Actions is configured to build and verify AMD64 images on `ubuntu-latest`; no remote workflow run has yet confirmed that CI path.
