# Secret Management

> **Implementation Status:** **Proposed Secret Management Controls (Not Yet Implemented).** Cloud Run identities, Google Secret Manager integration, automated CI secret scanning, and GitHub push protection are not yet configured in this repository.

## 1. Core Principles

- **Repository hygiene is necessary, not sufficient:** `.gitignore` helps prevent accidental commits of untracked local files (such as `backend/.env`), **but `.gitignore` alone does not prevent secret exposure**—it does not protect files that are already tracked in Git, secrets pasted into code/docs/fixtures, or credentials logged at runtime.
- **Public client config vs. private backend credentials:**
  - *Public client configuration* (such as Firebase mobile app identifiers/routing config used by the Flutter client) is not a replacement for backend authorization and must still be paired with restrictive Firestore Security Rules and server-side checks.
  - *Private backend credentials* (such as `GEMINI_API_KEY`, service-account credentials, third-party government API tokens, or encryption keys) must remain strictly on the backend and must **never** be embedded in `apps/mobile/` or committed to Git.

## 2. Local Development Credential Handling

- Copy `backend/.env.example` to `backend/.env` locally; never commit `backend/.env` or environment variants (`.env.local`, `.env.production`).
- Prefer **Application Default Credentials (ADC)** (`gcloud auth application-default login` scoped to non-production projects) or local Firebase emulators over downloading long-lived service-account JSON key files.
- If a non-production key file is ever unavoidable outside Git, keep it outside the repository tree or in gitignored paths, and remove it promptly when no longer needed.
- Never share credentials, `.env` files, tokens, or API keys in chat messages, pull request descriptions, screenshots, application logs, or documentation.

## 3. Cloud Run and Production Secret Handling (Proposed)

- **Dedicated Cloud Run service identities:** Each Cloud Run service and background worker must run under a dedicated, environment-specific Google Cloud service account rather than the default compute service account.
- **Least-privilege IAM:** Grant each service account only the minimum IAM roles needed (e.g., scoped Firestore access, specific Secret Manager secret accessor roles—never broad `Editor` or `Owner` roles).
- **Google Secret Manager:** Production secrets (e.g., `GEMINI_API_KEY` and any future authorized integration credentials) must be stored in Google Secret Manager and injected into Cloud Run at runtime via secret bindings—never baked into Docker images (`infrastructure/docker/`) or GitHub Actions logs.

## 4. Rotation, Revocation, and Incident Response

- **Secret rotation:** Establish scheduled rotation for API keys and integration secrets, plus immediate rotation whenever team membership changes or exposure is suspected. Using Secret Manager versions allows staged rollout without hardcoding secrets.
- **Credential revocation:** Unused service-account keys, personal tokens, and stale integration credentials must be revoked immediately via Google Cloud IAM / provider consoles.
- **Secret exposure incident response:** If a secret or credential is exposed (even briefly in a local commit, CI log, or chat):
  1. **Revoke and rotate** the exposed credential immediately at the provider (Google Cloud / Gemini / Firebase).
  2. **Assess impact** using cloud audit logs for unauthorized access.
  3. **Purge from history / artifacts** if committed locally or pushed (coordinate history rewrite with maintainers if pushed; remember that revocation is mandatory because pushed commits may already be cached).
  4. **Report privately** following [SECURITY.md](../../SECURITY.md) without posting secret values in issue trackers.

## 5. Planned Automated Preventive Controls

Once CI/CD and GitHub repository settings are expanded beyond scaffold validation:

- **Automated secret scanning:** Add pre-commit hooks and CI secret-scanning checks (in `.github/workflows/`) to block patterns matching API keys, private keys, and service-account JSON payloads.
- **GitHub push protection:** Enable GitHub secret scanning and push protection (where supported by repository plan/visibility) to reject pushes containing detected credentials before they reach the remote repository.
