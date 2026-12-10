# Final Backend Regression and Security

## Primary backend

Workspace: `GovSavi-milestone02`, branch `feature/milestone02-journey-planner`.
Full test command `./.venv/bin/python -m pytest -p no:cacheprovider -q`:
**897 passed, 10 skipped**. Skips are Firebase/Auth/Firestore emulator scenarios;
emulators were not enabled. Ruff check passed; Ruff format check reported 146
files already formatted; `mypy --cache-dir=/tmp/govsavi-mypy-cache app` passed
with no issues in 97 sources; scaffold validation and `git diff --check` passed.

## Embedded backend

Workspace: `GovSavi/backend`, branch `feature/govai-assistant-api`.
Read-only audit full command `./.venv/bin/python -m pytest -p no:cacheprovider
-q`: **820 passed, 10 skipped**. Ruff check passed; Ruff format check reported
137 files formatted; Mypy passed with no issues in 91 sources using
`/tmp/govsavi-embedded-mypy-cache`; `git diff --check` passed. Root scaffold
validation fails on the ignored Gradle cache leaf documented separately.

Privacy inspection confirms Life Navigator preflight is invoked in the actual
primary request schema and again in its service, and in the embedded schema and
service via the shared AI firewall. API tests check generic rejection and no
echo/log for synthetic patterns. This is bounded pattern filtering, not
comprehensive PII detection.

Guest routes are limited to public discovery/assistant policies. GovAI responses
are no-store and do not persist conversations. Journey Preview does not accept
citizen fields or persist. Tests use synthetic data. Production Firebase,
Firestore, Gemini, Cloud Run, emulator execution, and a fresh dependency/container
security audit were not performed. Live providers remain disabled by default.
