# Backend Dependency Management

> **Current Status (2026-12-06):**
> - Runtime and development direct pins remain in `backend/requirements.txt` and `backend/requirements-dev.txt`.
> - Four Linux lockfiles contain the transitive dependency sets and hashes for ARM64/AMD64 runtime and development targets; all four installed successfully on the pinned Trixie base using binary-only, hash-enforced pip commands and passed `pip check`.
> - All four Trixie images built successfully. Both development images passed tests, lint, formatting, typing, dependency consistency, and `pip-audit`.
> - No Python dependency versions or lockfiles were changed during the Trixie migration.

## 1. Runtime and Development Dependency Separation

Production and development dependencies are strictly separated under `backend/`:

- **[`backend/requirements.txt`](../../backend/requirements.txt)** — Direct runtime dependencies only (`fastapi==0.165.2`, `uvicorn==0.55.0`, `pydantic==2.14.4`, `pydantic-settings==2.16.4`, `firebase-admin==7.8.0`, `google-genai==3.7.0`, `httpx==0.28.1`, `python-dotenv==1.2.4`, `python-multipart==0.0.34`). `pip` and development/test packages must never be added as runtime dependencies.
- **[`backend/requirements-dev.txt`](../../backend/requirements-dev.txt)** — References `-r requirements.txt` and adds development, testing, linting, type-checking, and auditing tools (`pytest==9.2.0`, `pytest-asyncio==1.5.0`, `pytest-cov==7.1.0`, `ruff==0.17.6`, `mypy==2.4.1`, `pip-audit==2.10.1`).
- **[`backend/pyproject.toml`](../../backend/pyproject.toml)** — Stores development tooling configuration (`ruff`, `pytest`, `mypy`) only. Dependency lists are intentionally not duplicated there.
- **[`backend/Dockerfile`](../../backend/Dockerfile)** — Enforces separation at build time using the architecture-specific hashed lockfiles. Both targets install only binary distributions with `--require-hashes`, run `pip check`, and use the hash-pinned bootstrap pip lock. The shared base is pinned to Python 3.12.16 on Debian Trixie and applies the approved exact OpenSSL and libzstd security package versions.

## 2. Python 3.12 Compatibility Policy & Pip Version

- **Target Python version:** Python **3.12** (see [Python Environment Setup](./python-environment.md)).
- **Local tested baseline:** Python **3.12.5** (macOS ARM64 Homebrew) with **pip 26.3**.
- **Container baseline:** `python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`, bootstrapped with hash-verified `pip==26.3`.
- **OS security package pins:** OpenSSL packages use `3.5.10-1~deb13u1`; `libzstd1` uses `1.5.7+dfsg-1+deb13u1`. These Debian security versions were confirmed available for ARM64 and AMD64.

## 3. Verification Workflows

### Native Local Virtual Environment (`backend/.venv/`)

```bash
cd backend
source .venv/bin/activate
python -m pip check
python -m pip_audit --strict --desc on
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m mypy app
```

### Container-Based Verification (Docker Compose)

```bash
docker compose run --rm backend python -m pip check
docker compose run --rm backend python -m pip_audit --strict --desc on
docker compose run --rm backend python -m pytest -q
docker compose run --rm backend python -m ruff check .
docker compose run --rm backend python -m ruff format --check .
docker compose run --rm backend python -m mypy app
```

### Continuous Integration (`.github/workflows/ci.yml`)

The workflow builds runtime and development images on `ubuntu-latest` (Linux AMD64), runs the checks inside the development image, verifies runtime health and non-root execution, scans the runtime image, enforces a critical-finding gate, and retains the scan report and CycloneDX SBOM as a 30-day artifact. The workflow syntax and local scanner invocation were checked; the workflow has not yet been run on GitHub.

## 4. Reproducibility and Revalidation

The direct requirements files are human-maintained inputs; image builds install from the generated hashed lockfiles. The Trixie lock compatibility checks were executed separately for each architecture and target:

```bash
python -m pip install --only-binary=:all: --require-hashes -r requirements.bootstrap.lock
python -m pip install --only-binary=:all: --require-hashes -r requirements.linux-arm64-runtime.lock
python -m pip check
```

Use the corresponding lockfile for each target and architecture. The ARM64 checks ran natively on Apple Silicon; AMD64 checks ran under emulation on Apple Silicon. They do not constitute native AMD64 or Windows verification.

The following maintenance remains necessary:

- Regenerate locks only from a controlled Linux environment when a dependency change is approved; do not generate Linux locks from macOS `pip freeze`.
- Retest both architecture targets after any lock, base image, or OS package update.
- Recheck Debian security advisories and Trivy findings; the current Trixie runtime scan still reports OS HIGH findings and a setuptools inventory discrepancy.
- Review the CI artifact and gate behavior on GitHub before using it as a production release control.

## 5. Controlled Upgrade and Review Procedures

- **Uncontrolled upgrades are prohibited:** Never run unpinned `pip install --upgrade` against production environments or silently downgrade dependencies.
- **Controlled upgrade workflow:**
  1. Review release notes, CVEs, and alignment with [ADR 0001](../decisions/0001-preserve-existing-technology-stack.md).
  2. Update only the intended direct pin in `backend/requirements.txt` or `backend/requirements-dev.txt`.
  3. Rebuild the `development` and `runtime` container images and verify in `backend/.venv/`.
  4. **Mandatory retesting:** Re-run `pip check`, `pip_audit --strict --desc on`, `pytest`, `ruff`, and `mypy`, and re-verify both AMD64 and ARM64 container builds.

## 6. Trusted Sources, Credentials, and Verification Environment

- **Trusted package sources:** Install packages only from official PyPI (`https://pypi.org/simple`) over TLS unless an explicitly approved internal mirror is adopted.
- **No embedded credentials:** Never place tokens, PyPI credentials, or private index secrets inside `requirements*.txt`, `pyproject.toml`, `Dockerfile`, or `compose.yaml`.
- **Verification environment:** Container builds and checks recorded here were executed through Docker Desktop on macOS Apple Silicon. AMD64 validation was emulated; Windows and native AMD64 host verification remain unperformed.
