# Dependency Security

> **Verification Attribution:** The host audit/remediation in Sections 1–3 and container scans in Section 5 were run locally on **2026-12-06**. The Linux AMD64 image was executed under emulation on Apple Silicon. The CI gate is configured but has not yet been run on GitHub; `actionlint` was unavailable.

## 1. Initial Vulnerability Audit (Historical Baseline — 2026-12-06)

An initial `pip-audit` scan of `backend/.venv` reported vulnerabilities solely in the environment's outdated `pip` package:

- **Pip version:** `24.2`
- **Reported vulnerability entries:** `12` (containing duplicate entries across findings)
- **Unique vulnerability IDs:** `6`
- **Affected packages:** `1` (`pip`)
- **Audit exit code:** `1`

### Reported Vulnerability IDs

- `PYSEC-2026-1795`
- `PYSEC-2026-1796`
- `PYSEC-2026-2875`
- `PYSEC-2026-2876`
- `PYSEC-2026-196`
- `PYSEC-2026-3721`

No vulnerabilities were reported in the installed direct application dependencies during that scan.

## 2. Remediation Performed (2026-12-06)

- Upgraded **only `pip`** inside the project virtual environment (`backend/.venv/`).
- **Previous version:** `24.2`
- **New version:** `26.3`
- No application dependency upgrades were shown in the remediation output.

## 3. Post-Remediation Verification Results (2026-12-06)

After upgrading `pip` to `26.3`, the project owner reported the following post-remediation results:

- **Vulnerability scan (`pip-audit`):** No known vulnerabilities found
- **Audit exit code:** `0`
- **Dependency consistency (`pip check`):** No broken requirements found
- **Smoke tests:**
  - Native cryptography functional encryption/decryption test passed
  - Firebase and Firestore imports passed
  - Google Gemini SDK (`google-genai`) import passed
- **Verification date:** `2026-12-06`

## 4. Audit Scope Limitations

A clean `pip-audit` result **is not proof of complete application security**:

- Vulnerability scanners detect only **known advisories** published in the audit database at scan time; zero-day or newly disclosed issues are not caught automatically.
- Dependency audits do not verify application authorization logic, Firestore Security Rules, prompt-injection safeguards, Cloud Run IAM policies, secret management, or Linux container base-image packages.
- Results on macOS ARM64 (`Python 3.12.5`) do not substitute for re-auditing the Linux target environment used for CI and Google Cloud Run.

## 5. Linux Container Image Scan (2026-12-06)

Trivy `0.77.0` scanned the ARM64 and AMD64 Trixie runtime images locally with vulnerability DB v2 updated `2026-12-06 01:12:45 UTC`. Both architectures produced the same counts:

- **OS packages:** 12 UNKNOWN, 74 LOW, 62 MEDIUM, 47 HIGH, 0 CRITICAL.
- **Python packages:** 0 UNKNOWN, 1 LOW, 1 MEDIUM, 1 HIGH, 0 CRITICAL.
- **Combined:** 198 findings (48 HIGH, 0 CRITICAL).
- The earlier Bookworm runtime baseline recorded 384 findings: 12 UNKNOWN, 129 LOW, 156 MEDIUM, 85 HIGH, and 2 CRITICAL. Do not interpret the lower Trixie count or zero CRITICAL findings as proof that the images are secure.
- The 47 OS HIGH findings represent 11 unique CVEs. Their Trivy JSON records have no `FixedVersion` in this database snapshot; the Perl finding is marked `fix_deferred`. Recheck current Debian advisories before changing package versions.
- Trivy reports `setuptools==70.3.0` / `CVE-2025-47273` as one Python HIGH finding and includes it in the runtime SBOM. The JSON reports `FixedVersion: "78.1.1"` and `Status: "fixed"`, so the CI policy classifies it as a fixable HIGH and fails. However, `python -m pip show setuptools` reported it absent from both runtime images. Trivy also warned that third-party SBOM data can lead to inaccurate detection. This attribution discrepancy remains unresolved; the finding is not suppressed or treated as a confirmed installed dependency.

The two runtime CycloneDX SBOMs were generated and parsed locally. The CI workflow now fails on CRITICAL findings and HIGH findings with a non-empty `FixedVersion`, reports unfixed HIGH findings for owner review, and runs its complete scan and SBOM generation before the gate. The artifact upload uses `if: always()` and retains both for 30 days, including after gate failure. Scanner execution errors fail the scan step. The workflow and gate still require a GitHub Actions run.

For a competition prototype, keep usage limited to controlled demonstrations with synthetic data and restricted local access. These scan findings have not been accepted on the owner's behalf; obtain explicit owner risk review before broader distribution, public exposure, or any real-citizen-data use.

## 6. Future Security Requirements

- **Controlled security patch updates:** Establish a regular triage and patch workflow to review, bump, retest, and re-lock pins when advisories appear. Do not change approved Debian security versions or Python dependency versions without the required owner approval.
- **Finding disposition:** Resolve the setuptools attribution or obtain explicit owner disposition for the fixable HIGH. Review all 47 unfixed OS HIGH entries against current Debian advisories; do not suppress findings to make the gate pass.
- **Before production:** Obtain explicit owner disposition for all 47 unfixed OS HIGH entries and resolve the setuptools attribution. Apply approved package updates where appropriate, then rebuild and rescan the selected deployment target.
- **Secret scanning:** Enable pre-commit and CI secret scanning plus GitHub push protection (see [Secret Management](./secret-management.md)).
- **CI confirmation:** Run the updated workflow on GitHub and review its scan report, SBOM, and gate behavior before relying on them as release controls.
- **Production target review:** Confirm the Cloud Run architecture and deployment configuration, then repeat validation on the selected production target.
- **Trusted package source policy:** Document and enforce the approved package index and mirror policy if private registries are introduced.
- **Ongoing image scanning:** Re-scan before releases and after base-image, OS package, or lockfile changes. Keep all findings visible and remediate through reviewed updates rather than suppressions.


## 7. Runtime-Only Pip Removal (2026-12-07)

The owner approved removing unnecessary pip tooling from the final runtime, retaining
it in development. Investigation traced the blocking setuptools `70.3.0` inventory to
pip's vendored `pkg_resources`/SBOM and bootstrap layer, not a standalone setuptools
installation. Full pip removal after hash-enforced installation, `pip check` and
inventory recording removes that inventory from the merged runtime filesystem.
No ignored findings, metadata-only deletion or scanner/policy changes were used.

Both architecture runtime scans with Trivy 0.77.0 and the same frozen December 6 DB
now report zero Python findings, zero CRITICAL, and 47 unfixed OS HIGH findings; the
unchanged gates exit 0. Both development images pass all 130 tests and dependency
audits; pip remains installed there. Lockfiles and security package pins are unchanged.
No real Firebase, Firestore or Gemini service was contacted. This supersedes the
unresolved attribution status recorded in section 5, while preserving that history.
See [container security](container-security.md#4-approved-pip-free-runtime-remediation-2026-12-07)
for the complete evidence, package/CVE grouping and remaining production restrictions.
