# Container Security

> **Status:** The Trixie runtime and development images have been built and verified locally. These results are not a production-readiness claim. The CI gate is configured but has not yet been run on GitHub; `actionlint` was unavailable, so workflow validation was limited to YAML parsing. Windows has not been tested.

## 1. Verified Container Controls

- **Pinned base image:** `python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` (Python 3.12.16; Debian 13).
- **Approved Debian security updates:** The base stage installs exact Trixie security versions of `libssl3t64`, `openssl`, and `openssl-provider-legacy` (`3.5.10-1~deb13u1`), and `libzstd1` (`1.5.7+dfsg-1+deb13u1`). Debian's security repository provided the packages for both architectures; the install simulation listed exactly four upgrades.
- **Dependency integrity:** Runtime and development dependencies use architecture-specific lockfiles, binary-only installation, SHA-256 hash enforcement, and build-time `pip check`. The bootstrap pip lock is also hash-verified.
- **Runtime/development separation:** Runtime images contain `app/`; development images contain tests and development tooling.
- **Non-root execution:** All four images run as `appuser` UID/GID `10001`.
- **Compose hardening:** The development port binds to `127.0.0.1`; Compose enables `no-new-privileges` and drops all capabilities. No privileged mode, host networking, Docker socket, or unnecessary host mounts are configured.
- **Build-context protection:** `backend/.dockerignore` excludes nested credentials, local data, virtual environments, caches, and metadata while preserving application, tests, and lockfiles. A synthetic BuildKit context test confirmed 24 representative sensitive/cache fixtures were excluded and all 9 required-path fixtures were included.
- **Startup and health:** The runtime uses an exec-form Uvicorn command and a bounded HTTP health check. Both runtime images returned the expected HTTP 200 health response and stopped gracefully.

## 2. Local Verification and Vulnerability Results

- ARM64 was executed natively on Apple Silicon; AMD64 was executed under emulation on Apple Silicon. These results do not represent native AMD64 or Windows testing.
- Both runtime images passed Python/import/cryptography checks. Both development images passed all 13 tests, Ruff lint/format checks, Mypy, `pip check`, and `pip-audit`.
- Trivy `0.77.0`, vulnerability DB v2 updated `2026-12-06 01:12:45 UTC`, reported the same results for each Debian 13.8 runtime image:
  - OS packages: 12 UNKNOWN, 74 LOW, 62 MEDIUM, 47 HIGH, 0 CRITICAL.
  - Python packages: 0 UNKNOWN, 1 LOW, 1 MEDIUM, 1 HIGH, 0 CRITICAL.
  - Combined: 198 findings, including 48 HIGH and 0 CRITICAL.
- The recorded Bookworm runtime baseline was 384 findings (12 UNKNOWN, 129 LOW, 156 MEDIUM, 85 HIGH, 2 CRITICAL). The Trixie results have 186 fewer total findings and no CRITICAL findings. A zero-critical result is not a security pass; all findings remain in the scan reports.
- The remaining OS HIGH entries span 11 unique CVEs. The Trivy report has no fixed version for these Trixie package versions (the Perl finding is marked `fix_deferred`); review Debian advisories again before future upgrades.
- The 47 OS HIGH findings have no `FixedVersion` in the saved Trivy JSON and are reported for owner risk review. The Python HIGH finding is `CVE-2025-47273` for `setuptools==70.3.0`; its JSON has `FixedVersion: "78.1.1"` and `Status: "fixed"`. The new CI policy treats any HIGH with a non-empty `FixedVersion` as fixable and fails the gate on it.
- `python -m pip show setuptools` reported the package absent in both runtime images. Trivy also warned that third-party SBOM data can result in inaccurate detection. The attribution discrepancy remains unresolved; it is not suppressed or treated as a confirmed installed dependency. Until the owner resolves the attribution, the existing reports predict that CI will fail on the fixable-HIGH gate.

The JSON vulnerability reports and CycloneDX SBOMs were saved outside the repository. The CI workflow now generates the complete scan report and SBOM before applying the gate, then uploads both with `if: always()` for 30 days, including when a security gate fails. Scanner command errors also fail the job.

## 3. Production Controls Still Required

- Resolve the setuptools attribution and obtain owner disposition for the current fixable HIGH before treating CI as passing; do not suppress the finding.
- Before production deployment, obtain owner disposition for all 47 unfixed OS HIGH findings and resolve the setuptools attribution; update affected packages only through an approved, tested change, then rebuild and rescan.
- Reassess unresolved OS findings against current Debian security advisories and refresh the pinned base/package versions through an approved, tested change.
- Run the updated GitHub Actions workflow and review its retained report and SBOM before relying on its CI gates.
- For competition-prototype demonstrations, keep the service local or otherwise access-restricted, use synthetic data only, and do not claim the findings are accepted or remediated. Obtain explicit owner risk review before any broader distribution or real-citizen-data use.
- Select and verify the Cloud Run architecture and deployment configuration.
- Use a dedicated least-privilege Cloud Run service account and Secret Manager bindings; never place service-account JSON keys in images or mobile code.
- Define fail-closed production configuration, restrict ingress/egress, and evaluate read-only filesystem support without breaking development tooling.
- Continue to treat `/api/v1/health` as process liveness only; it does not verify Firestore, Firebase Authentication, Gemini, or other external services.
