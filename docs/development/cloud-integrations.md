# Cloud Integration Providers and Runtime Use

## Status and scope

GovSavi retains lazy client foundations for Firebase Admin, Cloud Firestore,
and Google GenAI. Current API modules now implement Firebase token
verification, owner-authorized workflows, and selected Firestore repositories
for accounts, catalogue, journeys, application drafts, submissions, receipts,
notifications, outbox events, and rate-limit counters. Other prototype
capabilities use synthetic or in-memory repositories. The app factory creates
provider objects without initializing SDK clients; an operation contacts a
provider only when its service requests it. The health endpoint remains
independent of cloud configuration and availability.

No production Firebase project, Firestore IAM grant/index, Secret Manager
reference, Cloud Run service, or outbox Job has been verified or provisioned.
Use the local Firebase Emulator Suite for persistence tests. See [Notification
Outbox](../architecture/notification-outbox.md), [Cloud Run service template](../../infrastructure/cloud-run/service.template.yaml),
and [notification Job template](../../infrastructure/cloud-run/notification-outbox-job.template.yaml)
for deployment boundaries.

Provider construction and configuration validation do not grant identity,
authentication, authorization, consent, or access to citizen data. A future
service must independently enforce the safety policy, authentication,
authorization, privacy controls, and input/output validation before performing
any operation.

## Provider architecture

The app factory stores one `FirebaseAppProvider`, `FirestoreClientProvider`,
and `GeminiProvider` on the FastAPI application's state. The dependency
functions `get_firebase_provider`, `get_firestore_provider`, and
`get_gemini_provider` return those app-scoped providers without initializing
clients. Service dependencies and repositories call a provider method only
when they need that integration.

Firestore and Gemini clients are cached within their provider and closed during
application shutdown. Firebase Admin applications are reused by a stable
provider-specific name and validated against the configured project; the
Firebase Admin SDK manages its application registry and does not expose a
matching close operation.

Providers map missing configuration and SDK initialization failures to the
existing generic `ServiceUnavailableError`. SDK exception text and credential
values are not returned in API errors or written to application logs. Providers
do not implement retries, network operations, repositories, or service logic.

## Configuration and authentication modes

Configuration is supplied through validated `Settings`, environment variables,
or an optional local `.env` file. See [Environment Configuration](./environment-configuration.md)
and [`backend/.env.example`](../../backend/.env.example). Never add credentials
or real project identifiers to the example file or source control.

### Firebase Admin

- `FIREBASE_PROJECT_ID` is required when the Firebase provider is requested.
- The provider uses Firebase Admin's Application Default Credentials (ADC)
  unless `GOOGLE_APPLICATION_CREDENTIALS` explicitly names a credential file.
- For local development or testing, set `FIREBASE_AUTH_EMULATOR_HOST` explicitly
  as `host:port`. Testing mode refuses to initialize Firebase without this
  emulator setting.
- The process environment must already contain the same emulator host as the
  validated setting. The provider verifies it and never writes process-wide
  environment variables. Values read only from a dotenv file are not exported
  for SDK use and therefore fail closed unless the process environment matches.
- Emulator initialization uses anonymous credentials; it does not load ADC.
- Production settings reject Firebase Auth and Firestore emulator endpoints.

### Firestore

- `GOOGLE_CLOUD_PROJECT` or `FIREBASE_PROJECT_ID` and
  `FIRESTORE_DATABASE_ID` are passed explicitly to the SDK.
- Non-emulator use loads the explicitly configured credential file or ADC only
  when the provider is requested. A service-account JSON key is not required;
  Cloud Run Workload Identity is the preferred deployed identity mechanism.
- Local development or testing requires an explicit `FIRESTORE_EMULATOR_HOST`
  in `host:port` form when a client is requested. The emulator client uses
  anonymous credentials and does not fall back to live Firestore. The value in
  process environment must match the validated setting; the provider never
  writes or changes the environment.

### Gemini / Google GenAI

- `GEMINI_MODEL` is exposed by the provider for future service calls; no prompt
  is sent by this foundation.
- `GEMINI_AUTH_MODE=api_key` requires `GEMINI_API_KEY` when the provider is
  requested.
- `GEMINI_AUTH_MODE=vertex_ai` requires `GOOGLE_CLOUD_PROJECT` and
  `GOOGLE_CLOUD_LOCATION`, and uses ADC or the explicitly configured credential
  file. No API key is required for this mode.
- Gemini client creation is denied in testing because there is no supported
  local Gemini emulator. This prevents tests from accidentally creating a live
  client.

Development and testing can start without cloud credentials. Provider use is
separate from startup: Firebase and Firestore calls require explicit local
emulator configuration in testing, and Gemini is not available in testing.
Staging and production reject emulator use. Production settings also require
the configured cloud projects and a supported Gemini authentication mode.

## Dependency injection and service requirements

Handlers and services depend on the relevant app-scoped provider through its
FastAPI dependency function. Dependency overrides and injected
client factories should be used in tests. Do not construct SDK clients in
module scope, during `create_app()`, or in health checks.

Providing a dependency does **not** automatically protect a route. Before
performing any side effect, a future service must explicitly:

1. Enforce the centralized safety policy; real identity verification,
   government submission, payments, and unauthorized citizen data transfer
   remain prohibited.
2. Authenticate the caller and authorize the requested action and resource
ownership independently.
3. Apply data minimization, consent, validation, safe error handling, and
   privacy-safe logging.
4. Use only a specifically authorized integration and validate its outputs.

Provider construction does not add endpoints or perform cloud operations.
The versioned API uses the modules and routes in `backend/app/api/v1/`.

## Testing strategy

Provider unit tests use synthetic project identifiers, fake credentials, and
mock client factories. They verify laziness, explicit project/database/model
configuration, emulator isolation, safe failures, dependency injection, and
client cleanup. Tests must not use real credentials or contact cloud services.
Use `APP_ENV=testing` for tests that exercise provider restrictions; never
override this safety boundary to enable live SDK clients.

## Limitations

- Client construction does not prove credentials are valid, a project exists,
  permissions are sufficient, a network endpoint is reachable, or a resource is
  safe to use.
- Application Default Credentials may use runtime identity or credential
  sources available to the process. Do not configure production credentials
  locally or grant the development process unnecessary cloud access.
- The installed Firebase and Firestore SDKs read emulator settings from process
  environment variables. Providers only verify that those values match
  validated settings; they do not mutate process-wide environment. Firebase
  Auth reads its emulator host at operation time, so do not change emulator
  environment variables while the process is running. Use one emulator host
  configuration per process; run applications requiring different hosts in
  separate processes. Providers fail closed on mismatches.
- Firebase Admin apps are managed by its process-level registry and are reused
  only when their configured project matches. The provider does not delete
  those app registrations during shutdown.
- Production authentication/revocation checks, Firestore permissions and
  indexes, TTL policies, and Cloud Run workload identity remain unverified.
- General API rate limits use Firestore in staging/production configurations;
  assistant and voice retain their specialized quotas. Production enforcement
  has not been exercised against a deployed multi-instance service.
- Gemini is disabled by default. Synthetic document assistance accepts no
  real files and does not send document material to Gemini.
- Synthetic application submissions never contact government systems or
  perform payments. The outbox worker requires an approved Cloud Run Job and
  schedule for durable periodic delivery in a deployed environment.
