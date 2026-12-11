# Container Security

> **Status:** Owner-approved runtime-only pip removal passes the unchanged vulnerability gate locally on ARM64 and AMD64 (2026-12-07). The original GitHub run failed its vulnerability policy gate, not its build or application checks. Historical results below are retained; see the remediation section for current evidence. No production-readiness claim is made.

## 1. Verified Container Controls

- **Pinned base image:** `python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` (Python 3.12.16; Debian 13).
- **Approved Debian security updates:** The base stage installs exact Trixie security versions of `libssl3t64`, `openssl`, and `openssl-provider-legacy` (`3.5.10-1~deb13u1`), and `libzstd1` (`1.5.7+dfsg-1+deb13u1`). Debian's security repository provided the packages for both architectures; the install simulation listed exactly four upgrades.
- **Dependency integrity:** Runtime and development dependencies use architecture-specific lockfiles, binary-only installation, SHA-256 hash enforcement, and build-time `pip check`. The bootstrap pip lock is also hash-verified.
- **Runtime/development separation:** Runtime images contain `app/`; development images contain tests and development tooling.
- **Non-root execution:** All four images run as `appuser` UID/GID `10001`.
- **Compose hardening:** The development port binds to `127.0.0.1`; Compose enables `no-new-privileges` and drops all capabilities. No privileged mode, host networking, Docker socket, or unnecessary host mounts are configured.
- **Build-context protection:** `backend/.dockerignore` excludes nested credentials, local data, virtual environments, caches, and metadata while preserving application, tests, and lockfiles. A synthetic BuildKit context test confirmed 24 representative sensitive/cache fixtures were excluded and all 9 required-path fixtures were included.
- **Startup and health:** The runtime uses an exec-form Uvicorn command and a bounded HTTP health check. Both runtime images returned the expected HTTP 200 health response and stopped gracefully.

## 2. Historical Local Verification and Vulnerability Results (2026-12-06)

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

- The pip-free runtime passes the local gate on both architectures; confirm the change in a future owner-authorized GitHub run. No finding was suppressed.
- Before production deployment, obtain owner disposition for all remaining unfixed OS HIGH findings; update affected packages only through an approved, tested change, then rebuild and rescan.
- Reassess unresolved OS findings against current Debian security advisories and refresh the pinned base/package versions through an approved, tested change.
- Run the updated GitHub Actions workflow and review its retained report and SBOM before relying on its CI gates.
- For competition-prototype demonstrations, keep the service local or otherwise access-restricted, use synthetic data only, and do not claim the findings are accepted or remediated. Obtain explicit owner risk review before any broader distribution or real-citizen-data use.
- Select and verify the Cloud Run architecture and deployment configuration.
- Use a dedicated least-privilege Cloud Run service account and Secret Manager bindings; never place service-account JSON keys in images or mobile code.
- Define fail-closed production configuration, restrict ingress/egress, and evaluate read-only filesystem support without breaking development tooling.
- Continue to treat `/api/v1/health` as process liveness only; it does not verify Firestore, Firebase Authentication, Gemini, or other external services.


## 4. Approved Pip-Free Runtime Remediation (2026-12-07)

### Original CI failure and attribution

[Run 47687067705](https://github.com/AkmalFikry027/GovSavi-AI-KASTHIRAM-DevFest-Sri-Lanka-2026/actions/runs/47687067705)
failed step 18, **Enforce Trivy CRITICAL and fixable HIGH vulnerability gate**, exit 1.
Builds, tests, dependency audit, runtime health/non-root/shutdown checks, scanner
execution, SBOM validation and artifact upload succeeded. It was the latest CI run
at investigation time, on foundation commit `059e16c244e54c3e011aaecdf0616b7460485276`.
CI reported 199 findings (48 HIGH, 65 MEDIUM, 75 LOW, 11 UNKNOWN, zero CRITICAL).
Its exact vulnerability database snapshot was not recovered; do not compare its
lower-severity counts to local results as a remediation effect.

The blocking finding was `CVE-2025-47273`, setuptools `70.3.0`, listed fix `78.1.1`,
status `fixed`, severity source GHSA. See the [upstream advisory](https://github.com/pypa/setuptools/security/advisories/GHSA-5rjg-fvgr-3xxf)
and [Debian tracker](https://security-tracker.debian.org/tracker/CVE-2025-47273).
`pip show`, `importlib.metadata`, installed dependency requirements and filesystem
inspection found no standalone setuptools distribution. Pip's `pkg_resources` is
vendored, however, and `pip/_vendor/vendor.txt` and `bom.cdx.json` both list setuptools
`70.3.0`. No `package_index.py` was found. This explains inventory attribution without
asserting that the complete reported vulnerable package was installed or declaring
a confirmed false positive. Installing unused setuptools would not replace that
vendored inventory and was rejected.

The inherited official base contains pip `25.0.1`; GovSavi's hash-verified bootstrap
replaces it with `26.3`. Both vendor inventories name setuptools `70.3.0`. The CI
finding's layer DiffID `sha256:de1d373cd9f08e7917203258962dc28cde86528acab8baab11e3702d0e8f3eae`
matches the custom pip bootstrap layer. Docker's immutable lower layers remain in
the image history. Ordinary uninstall whiteouts remove pip from the merged runtime
filesystem, and Trivy 0.77.0 respects that removal: both final reports and SBOMs no
longer report pip/setuptools. No flattening, layer rewriting, SBOM filtering, ignores,
scanner exclusions or policy changes were used.

### Implemented change and preserved controls

Only the runtime dependency-installation RUN changes: after binary-only,
hash-enforced installation and successful `pip check`, print a standard-library
`importlib.metadata` inventory, uninstall the complete pip distribution, and remove
ensurepip's bundled pip wheel. Development keeps pip and all required tools.
The final runtime is not expected to run `pip check` or install packages. Dependency
integrity is checked before removal and independently verified afterward.

The Python 3.12 slim-trixie index digest remains
`sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`;
Python is 3.12.16 and Debian is 13.8. OpenSSL/SSL pins remain
`3.5.10-1~deb13u1`, and Zstd remains `1.5.7+dfsg-1+deb13u1`. All dependency and
bootstrap locks, scanner pin, CI, gate, startup, health check and UID/GID 10001
remain unchanged. Existing CI uses pip only in development, so no CI edit is needed.

### Comparable before/after scans and runtime verification

The unchanged Trivy version is `0.77.0`; the CI scanner digest is
`sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36`.
The pinned scanner's version was checked. Local before/after scans used the same
native Trivy version and an isolated frozen copy of vulnerability DB v2 updated
`2026-12-06 01:12:45.359165251 UTC`, with `--skip-db-update`. No scanner-version or
database change explains the result. Each architecture has:

- Before: 198 total; 0 CRITICAL; 48 HIGH (1 fixable, 47 unfixed); 63 MEDIUM;
  75 LOW; 12 UNKNOWN. OS findings 195; Python findings 3.
- After: 195 total; 0 CRITICAL; 47 HIGH (0 fixable, 47 unfixed); 62 MEDIUM;
  74 LOW; 12 UNKNOWN. OS findings 195; Python findings 0.
- Unchanged security gate exit: **1 before, 0 after**. All CRITICAL still fail;
  HIGH with fixes still fail; unfixed HIGH remain visible. The six synthetic gate
  tests, including malformed-report fail-closed behavior, pass.
- Both CycloneDX 1.7 SBOMs parse successfully, contain 143 components, and have no
  pip/setuptools component. Raw reports, SBOMs and build/verification logs are only
  in ignored `backend/.venv/govsavi-security-investigation/`, not tracked files.

Post-removal verification uses `importlib.metadata` and standard-library tools:
all 55 application distributions exactly match the corresponding runtime lockfile
and baseline inventory minus pip. No application distribution was lost. All 87 OS
package versions exactly match the baseline. Pip distribution, vendored directory,
entry points (`pip`, `pip3`, `pip3.12`) and ensurepip installer wheel are absent.
Firebase Admin, Firestore, Gemini and cryptography imports and a synthetic Fernet
round trip pass. Both runtimes run as UID/GID 10001, return the exact documented
health JSON, produce server request IDs and structured completion logs, become
Docker-healthy and exit 0 on graceful shutdown. Localhost ports and container names
were unique; verification containers were removed, rollback images retained.
No Firebase, Firestore or Gemini operations were performed.

Docker inspect sizes are 380,363,735 -> 380,372,343 bytes for ARM64 and
356,608,332 -> 356,754,947 bytes for AMD64. Removal does not reclaim inherited layer
bytes; these are image storage measurements, not merged-filesystem savings. The
small increases do not negate removal from the final filesystem. A clean dependency
assembly stage was unnecessary, so the simpler multi-target structure was preserved.

Both rebuilt development targets passed all 130 tests, Ruff lint/format, Mypy,
`pip check` and `pip-audit --strict --desc on` (zero reported dependency vulnerabilities).
Tests and static checks ran without container network access; dependency audits used
external advisory access only. Local backend checks also passed, as did scaffold
validation, Docker Compose configuration, actionlint, gate tests and diff checks.

### Remaining HIGH findings and upstream availability

All remaining entries are OS/source-package findings with no `FixedVersion` in the
frozen report. Installed binary packages are present; this does not establish that
every source-package CVE is reachable through every binary. No reachability-based
suppression or risk acceptance was applied. The complete grouping is:

- [CVE-2026-76642](https://security-tracker.debian.org/tracker/CVE-2026-76642): `bsdutils=1:2.41.5-0+deb13u1`, `libblkid1=2.41.5-0+deb13u1`, `liblastlog2-2=2.41.5-0+deb13u1`, `libmount1=2.41.5-0+deb13u1`, `libsmartcols1=2.41.5-0+deb13u1`, `libuuid1=2.41.5-0+deb13u1`, `login=1:4.16.0-2+really2.41.5-0+deb13u1`, `mount=2.41.5-0+deb13u1`, `util-linux=2.41.5-0+deb13u1`. Status `affected`; severity source `not supplied`; 9 HIGH entries, none blocks the current gate without a listed fix.

- [CVE-2026-78408](https://security-tracker.debian.org/tracker/CVE-2026-78408): `bsdutils=1:2.41.5-0+deb13u1`, `libblkid1=2.41.5-0+deb13u1`, `liblastlog2-2=2.41.5-0+deb13u1`, `libmount1=2.41.5-0+deb13u1`, `libsmartcols1=2.41.5-0+deb13u1`, `libuuid1=2.41.5-0+deb13u1`, `login=1:4.16.0-2+really2.41.5-0+deb13u1`, `mount=2.41.5-0+deb13u1`, `util-linux=2.41.5-0+deb13u1`. Status `affected`; severity source `not supplied`; 9 HIGH entries, none blocks the current gate without a listed fix.

- [CVE-2026-78409](https://security-tracker.debian.org/tracker/CVE-2026-78409): `bsdutils=1:2.41.5-0+deb13u1`, `libblkid1=2.41.5-0+deb13u1`, `liblastlog2-2=2.41.5-0+deb13u1`, `libmount1=2.41.5-0+deb13u1`, `libsmartcols1=2.41.5-0+deb13u1`, `libuuid1=2.41.5-0+deb13u1`, `login=1:4.16.0-2+really2.41.5-0+deb13u1`, `mount=2.41.5-0+deb13u1`, `util-linux=2.41.5-0+deb13u1`. Status `affected`; severity source `not supplied`; 9 HIGH entries, none blocks the current gate without a listed fix.

- [CVE-2026-78410](https://security-tracker.debian.org/tracker/CVE-2026-78410): `bsdutils=1:2.41.5-0+deb13u1`, `libblkid1=2.41.5-0+deb13u1`, `liblastlog2-2=2.41.5-0+deb13u1`, `libmount1=2.41.5-0+deb13u1`, `libsmartcols1=2.41.5-0+deb13u1`, `libuuid1=2.41.5-0+deb13u1`, `login=1:4.16.0-2+really2.41.5-0+deb13u1`, `mount=2.41.5-0+deb13u1`, `util-linux=2.41.5-0+deb13u1`. Status `affected`; severity source `not supplied`; 9 HIGH entries, none blocks the current gate without a listed fix.

- [CVE-2026-54369](https://security-tracker.debian.org/tracker/CVE-2026-54369): `libacl1=2.3.2-2+b1`. Status `affected`; severity source `not supplied`; 1 HIGH entries, none blocks the current gate without a listed fix.

- [CVE-2025-69720](https://security-tracker.debian.org/tracker/CVE-2025-69720): `libncursesw6=6.5+20250216-2`, `libtinfo6=6.5+20250216-2`, `ncurses-base=6.5+20250216-2`, `ncurses-bin=6.5+20250216-2`. Status `affected`; severity source `nvd`; 4 HIGH entries, none blocks the current gate without a listed fix.

- [CVE-2026-119373](https://security-tracker.debian.org/tracker/CVE-2026-119373): `libsqlite3-0=3.46.1-7+deb13u2`. Status `affected`; severity source `not supplied`; 1 HIGH entries, none blocks the current gate without a listed fix.

- [CVE-2026-119374](https://security-tracker.debian.org/tracker/CVE-2026-119374): `libsqlite3-0=3.46.1-7+deb13u2`. Status `affected`; severity source `not supplied`; 1 HIGH entries, none blocks the current gate without a listed fix.

- [CVE-2026-119379](https://security-tracker.debian.org/tracker/CVE-2026-119379): `libsqlite3-0=3.46.1-7+deb13u2`. Status `affected`; severity source `not supplied`; 1 HIGH entries, none blocks the current gate without a listed fix.

- [CVE-2026-16742](https://security-tracker.debian.org/tracker/CVE-2026-16742): `libsystemd0=257.13-1~deb13u1`, `libudev1=257.13-1~deb13u1`. Status `affected`; severity source `not supplied`; 2 HIGH entries, none blocks the current gate without a listed fix.

- [CVE-2026-9538](https://security-tracker.debian.org/tracker/CVE-2026-9538): `perl-base=5.40.1-6+deb13u1`. Status `fix_deferred`; severity source `nvd`; 1 HIGH entries, none blocks the current gate without a listed fix.

Signed Trixie/main and Trixie-security repository indexes were queried in disposable
ARM64 and AMD64 containers. For util-linux and all related installed binaries,
`2.41.5-0+deb13u1` is still the candidate (bsdutils/login retain their Debian epoch
and compatibility version prefixes). No patched Trixie candidate was available for
the four requested util-linux CVEs. The [Debian source tracker](https://security-tracker.debian.org/tracker/source-package/util-linux)
marks them vulnerable/no DSA; newer fixed unstable packages are not a safe stable
package upgrade. For CVE-2026-78409 specifically, the [upstream advisory](https://github.com/util-linux/util-linux/security/advisories/GHSA-8f2p-47x3-43mv)
lists affected versions >=2.42 while Debian flags Trixie; that disagreement remains
for source/backport review, not automatic exclusion. Removing util-linux was rejected:
APT identifies it as essential and related libraries would remain. No broad upgrade
or cross-distribution package mixing was attempted. Other remaining CVEs and their
current Debian/upstream references are linked individually above.

The current official Python tag still resolves to the existing digest; no newer base
was available during investigation. The [latest stable Trivy release](https://github.com/aquasecurity/trivy/releases/tag/v0.77.0)
is also the existing version. Bookworm does not contain the affected code for the four
recent util-linux CVEs according to Debian, but has other vulnerabilities; switching
releases merely to change scan counts was rejected. Existing SSL/Zstd fixes remain.

### Rebuild and future update procedure

From the repository root, use unique tags and keep rollback images:

```bash
for arch in arm64 amd64; do
  for target in runtime development; do
    docker build --platform "linux/$arch" --progress=plain --target "$target" \
      -t "govsavi-backend:security-remediation-20261207-$arch-$target" backend
  done
done
```

Rebuilds enforce dependency hashes and binary wheels; signed Debian repository
availability is still an external build dependency, and no repository snapshot is
introduced by this change. Build logs record the dependency inventory before pip
removal. Verify final inventories against locks using standard-library metadata;
run tests, `pip check` and dependency audits in development, not the pip-free runtime.

Use the pinned scanner/version above to generate complete JSON and CycloneDX output,
then run `.github/scripts/trivy_security_gate.py` on each JSON. Download the database
once into an isolated cache, record its timestamp/hash, and use `--skip-db-update`
for all comparisons. Refresh the database for a new release assessment; a frozen
comparison is not a promise about future advisories. Future base updates require
owner approval, official multi-architecture digest verification, preservation or
replacement verification of SSL/Zstd security fixes, four-target rebuilds, exact
lock parity, runtime checks and a new scan/gate comparison. Never bypass the gate.

Local verification cannot establish a successful GitHub run of this pending change.
No remote workflow was triggered, no deployment performed, and no production risk
acceptance made. Native AMD64, Windows, Cloud Run configuration, authorization/privacy
controls and disposition of all remaining HIGH findings still require review.

## Current Local Verification (2026-12-11)

- Built the pinned AMD64 runtime target locally and scanned it with the pinned
  Trivy 0.77.0 image and a freshly downloaded vulnerability database. The report
  contains 190 findings: 47 HIGH, 55 MEDIUM, 70 LOW, 18 UNKNOWN, and 0 CRITICAL.
- All 47 HIGH findings have no `FixedVersion`; the unchanged repository gate
  passes while retaining the owner-risk-review requirement. Two LOW findings
  list a fixed `login`/`passwd` version (`1:4.17.4-2+deb13u1`), but the configured
  Debian repository did not offer that version. A trial pin failed the image
  build and was reverted; no gate or package policy was weakened.
- Strict `pip-audit` reports no known vulnerabilities after the ignored local
  backend environment was aligned to the existing hash-locked pip 26.3 bootstrap.
  `pip check` passes. No dependency lock changed.
- Trivy secret scanning reports 0 findings in backend and infrastructure.
  CycloneDX 1.7 SBOM generation completed with 143 components.
- The rebuilt runtime returned HTTP 200 from `/api/v1/health` as UID 10001 under
  a read-only filesystem, dropped capabilities, and `no-new-privileges`.

These local results do not accept the remaining HIGH findings or establish
production readiness. The scan JSON and SBOM were temporary local artifacts and
were not committed.
