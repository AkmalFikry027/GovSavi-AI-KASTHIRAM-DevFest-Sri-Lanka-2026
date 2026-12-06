# Environment Configuration and Isolation

> **Implementation Status:** **Proposed Environment Architecture (Not Yet Implemented).** Runtime config loading, fail-closed startup checks, Firebase projects, and Cloud Run deployments are not yet implemented.

## 1. Environment Tiers

GovSavi enforces strict separation across four operational tiers:

| Tier | `APP_ENV` (Proposed) | Firebase & Firestore Target | Data Policy | Credential Source |
|---|---|---|---|---|
| **Local Development** | `development` | Local Firebase Emulator Suite (`FIREBASE_AUTH_EMULATOR_HOST`, `FIRESTORE_EMULATOR_HOST`) | Synthetic data only (`data/demo/`) | Local `.env` (untracked) + ADC if non-prod GCP APIs are needed |
| **Automated Testing** | `test` | Ephemeral Firebase Emulator Suite instances | Deterministic synthetic test fixtures only | Ephemeral test env vars; zero production access |
| **Shared Dev / Staging** | `staging` | Dedicated non-production Firebase/GCP project | Synthetic or explicitly anonymized test data only | Cloud Run service identity + non-prod Secret Manager |
| **Production** | `production` | Dedicated production Firebase/GCP project | Real citizen data (governed by privacy & retention rules) | Dedicated Cloud Run service identity + prod Secret Manager |

## 2. Isolation Rules

- **Separate Firebase projects:** Shared development/staging and production must use completely separate Google Cloud and Firebase projects so rules, quotas, IAM permissions, and citizen records cannot cross boundaries.
- **Emulators for local & test workflows:** Local development (`backend/.env` copied from [backend/.env.example](../../backend/.env.example)) and automated test suites (`backend/tests/`) should target the Firebase Emulator Suite rather than shared cloud projects.
- **Synthetic data only in prototype & non-production tiers:** Prototype development, demos, and non-production testing must use synthetic citizen profiles and simulated government/identity providers only.
- **No production data in development:** Production citizen records, uploaded documents, or production Firestore exports must never be copied into local, test, or staging environments.

## 3. Credential and Access Boundaries

- **Environment-specific credentials:** API keys, service accounts, and Secret Manager entries must never be shared across environments.
- **Restricted production access:** Production Cloud Run, Firestore, and Secret Manager access must be restricted to minimal authorized operators with audit logging enabled.
- **No production credentials on developer machines:** Developer workstations must never hold production credentials or production service-account keys unless explicitly authorized for an emergency operational procedure with time-limited access.

## 4. Proposed Fail-Closed Startup Behavior

When backend configuration loading (`backend/app/core/config/`) is implemented, application startup must enforce fail-closed checks:

1. **Missing required production config:** If `APP_ENV=production` and required settings (such as `FIREBASE_PROJECT_ID`, `GOOGLE_CLOUD_PROJECT`, `ALLOWED_ORIGINS`, `TRUSTED_HOSTS`, or required secret references) are missing or empty, the application must refuse to start.
2. **Reject emulator settings in production:** If `APP_ENV=production` (or `staging`) and `FIREBASE_AUTH_EMULATOR_HOST` or `FIRESTORE_EMULATOR_HOST` is set, startup must fail immediately.
3. **Reject unsafe defaults in production:** `APP_DEBUG=true`, wildcard CORS (`*`) with credentials, or `DEMO_MODE=true` must be rejected in production builds.
4. **Explicit opt-in for real integrations:** `ALLOW_REAL_GOVERNMENT_SUBMISSIONS` and `ALLOW_REAL_IDENTITY_VERIFICATION` must default to `false` and remain disabled until official authorization, security review, and verification controls are in place.
