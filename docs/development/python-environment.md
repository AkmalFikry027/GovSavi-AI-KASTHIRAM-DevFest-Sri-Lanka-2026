# Python Environment Setup

> **Verification Status:**
> - **Tested (Owner-Verified — 2026-12-06):** macOS Apple Silicon (ARM64) using Homebrew Python `3.12.5` and `pip 26.3`.
> - **Container-tested (2026-12-06):** Python `3.12.16` on the pinned Debian Trixie base for ARM64 natively and AMD64 under emulation on Apple Silicon.
> - **Not tested:** Native AMD64, Windows PowerShell, and native Linux host setup instructions below.

## 1. Platform Setup Instructions (Python 3.12)

All workflows use an isolated virtual environment at `backend/.venv/` (ignored by `.gitignore`). Commands assume you start from the repository root (`GovSavi/`).

### macOS Apple Silicon (ARM64) — *Tested (Python 3.12.5, Homebrew)*

Confirm that the Homebrew Python binary reports `arm64` before creating the virtual environment:

```bash
cd backend
/opt/homebrew/bin/python3.12 -c "import platform; print(platform.machine())"
/opt/homebrew/bin/python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --no-cache-dir --only-binary=:all: "pip==26.3"
python -m pip install -r requirements-dev.txt
```

### macOS Intel (`x86_64`) — *Proposed (Requires Platform Verification)*

Verify native `x86_64` execution with Python 3.12:

```bash
cd backend
python3.12 -c "import platform; print(platform.machine())"
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --no-cache-dir "pip==26.3"
python -m pip install -r requirements-dev.txt
```

### Windows PowerShell — *Proposed (Requires Platform Verification)*

```powershell
cd backend
py -3.12 -c "import platform; print(platform.machine())"
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --no-cache-dir "pip==26.3"
python -m pip install -r requirements-dev.txt
```

### Linux Native Host — *Proposed (Requires Platform Verification)*

```bash
cd backend
python3.12 -c "import platform; print(platform.machine())"
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --no-cache-dir "pip==26.3"
python -m pip install -r requirements-dev.txt
```

> **Container Note:** The Docker images use Python `3.12.16` on a digest-pinned Debian Trixie base with approved Debian security package pins. Container verification does not imply production readiness; see [container security](../security/container-security.md) for unresolved scan findings and deployment controls.

## 2. Historical Compatibility Incident (macOS ARM64)

During initial macOS setup on **2026-12-06**:

- An Intel-based (`x86_64`) Anaconda Python installation was running under Rosetta on an ARM64 Mac.
- `cryptography` native bindings failed to load with unresolved OpenSSL symbols.
- Because `firebase-admin` and Google Cloud Firestore dependencies rely on `cryptography`, Firebase Admin and Firestore imports consequently failed.
- The previous environment was preserved (not committed) under `backend/.venv-backup/`.
- A fresh native ARM64 Homebrew Python (`3.12.5`) virtual environment was created at `backend/.venv/`, and a compatible precompiled ARM64 `cryptography` wheel was installed.
- Runtime imports (`firebase_admin`, `firestore`, `google.genai`) and `cryptography` encryption/decryption smoke tests subsequently passed.

*Note on root cause:* While switching from Intel-based Anaconda Python to a native ARM64 Homebrew Python environment with a precompiled ARM64 `cryptography` wheel resolved the failure, the exact underlying OpenSSL dynamic linkage defect in the prior environment was not conclusively established.

## 3. Environment & Security Safeguards

- **Verify Python architecture first:** Always check `platform.machine()` on the target Python 3.12 binary before creating `.venv/`.
- **Always use an isolated virtual environment:** Install backend dependencies only inside `backend/.venv/`, never into system or global Conda environments.
- **Avoid mixing incompatible native libraries:** Do not mix `x86_64`/Rosetta Python toolchains with ARM64 native extensions or shared libraries.
- **Prefer compatible precompiled `cryptography` wheels:** Avoid building `cryptography` from source against mismatched local OpenSSL headers when official precompiled wheels are available for your platform/architecture.
- **Preserve sandbox protections:** Do not disable operating system security features or coding agent sandbox protections to work around environment issues.
- **Never commit virtual environments or backups:** Both `.venv/` and `.venv-backup/` are excluded in [`.gitignore`](../../.gitignore) and pruned by [`scripts/validate_scaffold.sh`](../../scripts/validate_scaffold.sh).
- **Avoid personal absolute paths:** Use repository-relative paths (`backend/.venv/`) in shared scripts and documentation rather than user-specific home directory paths.
