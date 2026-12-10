# Environment Configuration and Isolation

> **Implementation Status:** Typed configuration, environment-safety validation, Firebase Authentication, Firestore-backed workflows, local and shared API rate-limit backends, and lazy Gemini clients are implemented. Staging/production Firebase and Firestore permissions, indexes, and deployment are not verified. See [Cloud Integrations](./cloud-integrations.md).

## 1. Environment Tiers

The intended environment separation is:

| Tier | `APP_ENV` value | Firebase & Firestore Target | Data Policy | Credential Source |
|---|---|---|---|---|
| **Local Development** | `development` | Local Firebase Emulator Suite (`FIREBASE_AUTH_EMULATOR_HOST`, `FIRESTORE_EMULATOR_HOST`) | Synthetic data only (`data/demo/`) | Local `.env` (untracked) + ADC if non-prod GCP APIs are needed |
| **Automated Testing** | `testing` (`test` is a compatibility alias) | Ephemeral Firebase Emulator Suite instances | Deterministic synthetic test fixtures only | Ephemeral test env vars; zero production access |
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

## 4. Configuration Validation

`Settings` validates the environment name, application port, API prefix, logging level, upload limit (1–100 MiB), CORS origin syntax, trusted-host syntax, emulator endpoint syntax, and project ID consistency. Development and testing do not require cloud credentials. Production configuration additionally requires matching Firebase and Google Cloud project IDs, explicit CORS origins and trusted hosts, and either a Gemini API key or Vertex AI mode.

Staging and production require Firestore-backed AI and general API rate limiting. The
process-local rate limiter is bounded and intended for development/test only; it
does not enforce a quota across Cloud Run instances. The Firestore limiter stores
hashed subject/category/window keys with a TTL timestamp. Public unauthenticated
routes use the ASGI peer address; arbitrary `X-Forwarded-For` values are ignored.
Voice and GovAI keep their existing specialized quota controls in addition to the
general route guard.

Environment validation also rejects:

- Debug mode in staging or production.
- Firebase or Firestore emulator endpoints in production.
- Wildcard production CORS origins or trusted hosts.
- Production demo mode and real government/identity feature flags in any environment.
- Mismatched Firebase and Google Cloud project IDs when both are configured.

`GEMINI_AUTH_MODE=vertex_ai` represents the ADC/Workload Identity authentication path and does not require `GOOGLE_APPLICATION_CREDENTIALS` or a JSON key. It requires both `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION`. `GEMINI_AUTH_MODE=api_key` requires `GEMINI_API_KEY` in production.

## 5. What Validation Does Not Do

These checks do **not** prove that a project exists, credentials are valid, a caller is authorized, a service is reachable, or a cloud resource is safe to use. Firebase, Firestore, and Gemini client providers are lazy and do not create clients until explicitly requested by a service dependency. They provide no authentication, database operations, AI generation, or authorization. Client creation may load ADC or construct an SDK client, but performs no application data operation. Emulator SDKs read process environment variables; providers require those values to match validated settings and never mutate the environment. If emulator settings are loaded only from a dotenv file, export matching process variables before requesting those providers. CORS and trusted-host middleware, request upload enforcement, and real submission workflows remain unimplemented. Real government submissions and real identity verification remain rejected until their integrations are authorized and implemented.
