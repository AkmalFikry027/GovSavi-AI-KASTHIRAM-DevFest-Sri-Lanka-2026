# Final Security and Regression Report

## Commands and outcomes

Embedded backend (`backend/`):
- `./.venv/bin/python -m pytest -p no:cacheprovider -q`: **843 passed, 10 skipped**.
- `./.venv/bin/python -m ruff check app tests`: pass.
- `./.venv/bin/python -m ruff format --check app tests`: pass (144 files).
- `./.venv/bin/python -m mypy --cache-dir=/tmp/govsavi-m11-root-mypy app`: pass, 96 source files.
- `git diff --check`: pass.
- `bash scripts/validate_scaffold.sh`: fails only on ignored pre-existing `apps/mobile/android/.gradle/9.9.3/expanded` empty leaf; left untouched.

Primary backend (`GovSavi-milestone02/backend/`):
- `./.venv/bin/python -m pytest -p no:cacheprovider -q`: **897 passed, 10 skipped**.
- Ruff lint/format: pass (146 files).
- Mypy with `/tmp/govsavi-m11-primary-mypy`: pass, 97 source files.
- `bash scripts/validate_scaffold.sh`: pass.

The ten skips in each suite are emulator-dependent Firebase/Auth/Firestore scenarios; no emulators were enabled. The workflow defines container security checks, but no claim is made that its AMD64 scan ran locally. No production Firebase, Firestore, Gemini, Cloud Run, credential or real citizen data validation occurred.

Hosted workflow [48473602791](https://github.com/AkmalFikry027/GovSavi-AI-KASTHIRAM-DevFest-Sri-Lanka-2026/actions/runs/48473602791) passed the root embedded-backend pytest suite (**843 passed, 10 skipped**), Ruff lint/format, Mypy, dependency audit, non-root health check, Trivy policy/security gate, SBOM validation and scaffold job. The primary backend suite and static checks were run locally from its own worktree.

The local root scaffold validator still flags the pre-existing ignored empty `apps/mobile/android/.gradle/9.9.3/expanded` cache leaf; it was preserved. The hosted fresh-checkout scaffold job passes.
