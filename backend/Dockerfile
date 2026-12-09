# ==============================================================================
# GovSavi Backend — Multi-Target Container Definition
# ==============================================================================
# STATUS: FOUNDATIONAL CONTAINER CONFIGURATION (NOT PRODUCTION-READY).
#
# Base image notice:
#   Selected on 2026-12-06 for controlled validation:
#   `python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`
#   resolves to Python 3.12.16 and provides Linux AMD64 and ARM64 manifests.
#   Runtime and development targets were built and verified for ARM64 and AMD64.
#   ARM64 ran natively on Apple Silicon; AMD64 ran under emulation.
#   Native AMD64, Windows, and production deployment remain unverified.
#
# Health check notice:
#   `GET /api/v1/health` verifies application process liveness ONLY; it does
#   not verify Firestore, Firebase Authentication, Gemini, or external APIs.
# ==============================================================================

FROM python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Apply approved Debian security updates with explicit package versions.
RUN apt-get update && \
    apt-get install --yes --only-upgrade --no-install-recommends \
      libc-bin=2.41-12+deb13u6 \
      libc6=2.41-12+deb13u6 \
      libssl3t64=3.5.10-1~deb13u1 \
      libzstd1=1.5.7+dfsg-1+deb13u1 \
      openssl=3.5.10-1~deb13u1 \
      openssl-provider-legacy=3.5.10-1~deb13u1 && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Create a dedicated non-root user and group with a writable home directory
# for local development tooling caches.
RUN groupadd --system --gid 10001 appuser && \
    useradd --system --uid 10001 --gid appuser --create-home appuser

# Bootstrap pip from a hash-verified wheel.
COPY requirements.bootstrap.lock ./
RUN python -m pip install --no-cache-dir --only-binary=:all: --require-hashes \
    -r requirements.bootstrap.lock && \
    rm requirements.bootstrap.lock

# ------------------------------------------------------------------------------
# Runtime target (excludes development, linting, typing, and test tooling)
# ------------------------------------------------------------------------------
# Keep installation tooling in the shared/development stages only. Uninstall the
# complete pip distribution (including vendored code and inventory), and remove
# ensurepip's bundled installer wheel after hash verification and dependency checks.
FROM base AS runtime

ARG TARGETARCH
COPY requirements.linux-arm64-runtime.lock requirements.linux-amd64-runtime.lock ./
RUN set -eu; \
    case "$TARGETARCH" in \
      arm64) lock="requirements.linux-arm64-runtime.lock" ;; \
      amd64) lock="requirements.linux-amd64-runtime.lock" ;; \
      *) echo "Unsupported TARGETARCH: $TARGETARCH" >&2; exit 1 ;; \
    esac; \
    python -m pip install --no-cache-dir --only-binary=:all: --require-hashes -r "$lock"; \
    python -m pip check; \
    python -c 'import importlib.metadata as m, json; print("Runtime dependency inventory before pip removal:", json.dumps(sorted((d.metadata["Name"], d.version) for d in m.distributions())))'; \
    python -m pip uninstall --yes pip; \
    rm -f /usr/local/lib/python3.12/ensurepip/_bundled/pip-*.whl; \
    rm -f requirements.linux-arm64-runtime.lock requirements.linux-amd64-runtime.lock

COPY --chown=appuser:appuser app ./app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; resp = urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3); sys.exit(0 if resp.status == 200 else 1)"]

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

# ------------------------------------------------------------------------------
# Development target (includes pytest, ruff, mypy, pip-audit, and tests)
# ------------------------------------------------------------------------------
FROM base AS development

ARG TARGETARCH
COPY requirements.linux-arm64-development.lock requirements.linux-amd64-development.lock pyproject.toml ./
RUN set -eu; \
    case "$TARGETARCH" in \
      arm64) lock="requirements.linux-arm64-development.lock" ;; \
      amd64) lock="requirements.linux-amd64-development.lock" ;; \
      *) echo "Unsupported TARGETARCH: $TARGETARCH" >&2; exit 1 ;; \
    esac; \
    python -m pip install --no-cache-dir --only-binary=:all: --require-hashes -r "$lock"; \
    python -m pip check; \
    rm -f requirements.linux-arm64-development.lock requirements.linux-amd64-development.lock

COPY --chown=appuser:appuser app ./app
COPY --chown=appuser:appuser tests ./tests
RUN chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; resp = urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3); sys.exit(0 if resp.status == 200 else 1)"]

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
