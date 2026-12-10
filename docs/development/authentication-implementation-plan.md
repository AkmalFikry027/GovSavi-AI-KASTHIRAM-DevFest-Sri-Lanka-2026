# Authentication Implementation Plan and API Contracts

The Step 11 account, profile, identity-assurance, simulation, deletion-request and
session-revocation routes are implemented locally. FastAPI-level tests use synthetic
principals and controlled adapters. A local Firebase Auth/Firestore emulator smoke
test also verified synthetic sign-up/sign-in, self-account initialization and read,
session revocation, rejection of the revoked token, and a fresh login. Emulator
concurrency/retention scenarios and container security checks remain pending; see the local
[Step 11 progress record](step-11-implementation-progress.md). See the
[architecture](../architecture/authentication-and-identity.md),
[threat model](../security/authentication-threat-model.md), and
[data model](../database/citizen-account-data-model.md).

## Implemented prototype API surface

Prefix `/api/v1` follows existing configurable API versioning. Every implemented protected route
requires a verified Firebase ID token with revocation/disabled checks. Guest discovery
remains a separate future public capability; existing health stays public. Registration,
login, refresh and client logout use Firebase SDKs, not new password/token endpoints.
No citizen-ID lookup, admin, document upload, authoritative verification, delegation,
or official-submission endpoint is proposed.

All protected responses should carry `Cache-Control: no-store`. Use existing
[API errors](api-error-contract.md): `error.code`, safe `message`, sanitized `details`,
server-generated `request_id`, and matching `X-Request-ID`. Client correlation IDs
are ignored. Success bodies below do not add an error envelope or expose Firebase
UID, permission assignments, authoritative references or audit histories.

Common failures for every route: 401 `AUTHENTICATION_REQUIRED` with Bearer challenge
(missing/invalid/expired/revoked/disabled credentials); 403 `PERMISSION_DENIED`
(disallowed account/permission); 413 `PAYLOAD_TOO_LARGE`; 422 `INVALID_REQUEST`
(strict schema errors); 429 `RATE_LIMIT_EXCEEDED` when limits are implemented;
503 `SERVICE_UNAVAILABLE` (dependency failure); unexpected failures use generic
500 `INTERNAL_ERROR`. Permission/status failures must not expose other accounts.
404 `RESOURCE_NOT_FOUND` masks absent or unauthorized foreign resources. Rate
limiting is a planned control, not an existing capability.

### POST `/accounts/me` — initialize account

- Authorization: authenticated UID may bootstrap only its own missing account;
  existing account must be active for idempotent success. Terminal/blocked accounts
  cannot recreate through bootstrap. No role requirement before account creation.
- Request: optional `preferred_display_name` (synthetic, at most 80 characters),
  `preferred_language` (`si|ta|en`, proposed default `en`), allowlisted
  `accessibility_preferences`. Unknown fields rejected; no account ID, status or role.
- Response: 201 with `citizen_id`, `account_status`, `profile` (preference fields,
  `created_at`, `updated_at`, `version`). Repeat returns 200 with existing own record,
  never overwrites preferences. Atomic UID mapping prevents duplicate accounts.
- Additional errors: 409 `RESOURCE_CONFLICT` for incompatible lifecycle/initialization
  state. Privacy: no contact/NIC/passport collection; notice UX must explain necessary
  processing in all three languages before use.

### GET `/accounts/me` — retrieve own account/profile

- Authorization: `account.read_self`; active account gets full minimal profile.
  Suspended/deletion-requested accounts get only `citizen_id`, `account_status` and
  safe deletion receipt status if applicable; no profile/identity fields. Disabled
  Firebase users cannot pass authentication; no recovery bypass is provided.
- Request: none. Response 200: `citizen_id`, `account_status`, and for active accounts
  `profile` with preference fields, server timestamps and `version`.
- Additional error: 404 `RESOURCE_NOT_FOUND` if no initialized account. Privacy:
  no UID, private lifecycle reason, permissions, contact data or arbitrary lookup.

### PATCH `/accounts/me/profile` — update preferences

- Authorization: active account, `profile.update_self`, matching owner binding.
- Request: `expected_version` and at least one allowed preference field; strict
  types, language enum, bounded name and allowlisted presentation preferences.
- Response 200: updated `profile` fields, server timestamps and new `version`.
- Additional errors: 404 absent profile, 409 `RESOURCE_CONFLICT` for version conflict.
  Privacy: no arbitrary attributes or medical details; reject security-state fields.

### POST `/accounts/me/deletion-requests` — request eligible deletion

- Authorization: `account.delete_request_self`, own account, recent authentication,
  explicit confirmation. Active/suspended may request; existing own pending request
  returns the same receipt after reauthentication. Disabled-user assisted recovery
  remains future scope. No deletion reversal endpoint.
- Request: `confirm_deletion=true`; no free-text reason or identity evidence.
- Response 202: opaque `deletion_request_id`, `account_status=deletion_requested`,
  `requested_at`. This is acceptance, never a claim that cleanup is complete.
- Additional errors: 409 incompatible terminal state; stale authentication uses
  generic 401 and client reauthentication guidance. Privacy: block ordinary access
  immediately; approved retention exceptions and cleanup tracked by privacy service.

### POST `/auth/sessions/revoke` — revoke all own sessions

- Authorization: active own account, `session.revoke_self`, recent authentication.
- Request: `confirm_all_sessions=true`. Response 204 only after Firebase confirms
  revocation; then client signs out. No token or session list returned.
- Additional errors: stale authentication 401; revocation uncertainty 503, never
  false success. A retry with an already revoked token gets 401; require fresh login
  to retry rather than weakening authentication. Privacy: no target UID in request.

### GET `/accounts/me/identity-assurance` — view own assurance

- Authorization: active own account, `assurance.read_self`.
- Request: none. Response 200: `state`, `evidence_class`, `assurance_level`, safe
  `provider_code`, `issued_at?`, `expires_at?`, `revoked_at?`; simulated evidence
  always includes existing `SIMULATION_METADATA`. Invalid/expired evidence cannot
  produce effective Level 2/3 assurance.
- Additional error: 404 absent state. Privacy: omit provider evidence, protected
  references, fraud scores and raw rejection details.

### POST `/accounts/me/identity-assurance/simulations` — synthetic attempt

- Authorization: active owner, `verification.simulate_self`, explicit demo confirmation,
  and `SafetyPolicy.enforce(SIMULATED_IDENTITY_VERIFICATION)` with demo mode enabled.
- Request: UUIDv4 `operation_id`, allowlisted `scenario_id`,
  `confirm_simulation=true`; never NIC, passport, biometric or uploaded evidence.
  Scenarios must be explicitly labelled
  synthetic and valid for this demonstration, not an arbitrary file/provider path.
- Response 200 for a synchronous deterministic attempt: `operation_id`, historical
  `outcome`, `currently_effective`, `issued_at?`, `expires_at?`, and fixed
  `SIMULATION_METADATA`, including rejected outcomes. Rejection is a workflow outcome,
  not a transport exception.
- Additional errors: 403 `SAFETY_POLICY_DENIED` with existing safe policy reason detail;
  409 current attempt/state conflict; 422 invalid fixture. Privacy: no raw fixture
  data returned, and simulation never authorizes a real transaction.

Step 11.6 implements the local service contract without exposing this proposed route.
The fixed catalog is `demo_success_v1` and `demo_rejection_v1`; these are outcome
selectors, never person fixtures. The typed request uses `operation_id`, `scenario_id`
and `confirm_simulation`; the response distinguishes historical outcome from current
effectiveness and includes fixed `SIMULATION_METADATA`. The service rechecks current
authorization inside the transaction and atomically stores assurance, events and an
account-scoped idempotency result. Valid assurance cannot be renewed; rejection
creates no Level 2 assurance. Replay does not extend 24-hour validity.

**Owner-approved prototype policy:** verification events and idempotency results each
retain for 30 days using `DEMO_VERIFICATION_EVENT_RETENTION_DAYS=30` and
`DEMO_VERIFICATION_IDEMPOTENCY_RETENTION_DAYS=30`. Missing configuration fails closed;
other values are rejected. Dependency wiring enables persistence only in
development/testing with demo mode enabled. Production retention remains unresolved
and these prototype settings are prohibited in staging/production.

The operation's `retention_until` is a logical deadline. While its document remains
present after that time, reuse conflicts. Once physical deletion removes the record,
a UUIDv4 alone cannot prove the original request age; replay protection ends and the
identifier can be reused. The project does not retain identifiers indefinitely.
Signed operation tokens or additional retained identifiers would need separate owner
approval before implementation.

### Required Step 11.8 emulator scenarios

- Concurrent identical operation IDs commit one operation result and one event pair;
  both callers receive the same historical outcome without extending expiry.
- Reuse of an operation ID with another scenario returns a safe conflict. The same
  UUID under a different citizen account resolves to a separate result.
- Retry after transaction abort keeps event IDs, operation IDs, outcome, timestamps
  and retention deadline stable; exhausting retries maps to a sanitized 503.
- Account suspension, UID-binding change/removal, or assurance-version change before
  commit prevents writes. Corrupt or missing linked records fail closed.
- A simulated success writes assurance, outcome events and operation result atomically;
  injected commit failure leaves none of those writes committed.
- Rejected outcome writes no Level 2 assurance. Valid assurance cannot be renewed;
  expiry at the exact 24-hour boundary denies protected assurance and can transition
  to a new explicitly requested attempt only after the approved state transition.
- Replay after expiry or revocation requires fresh current authorization and reports
  historical success as not currently effective.
- Emulator tests run only against an isolated ephemeral project, with no live cloud
  credentials, and only after retention policy has been approved and configured.
- Configure Firestore TTL separately for collection groups `verification_events` and
  `verification_operations`, field `retention_until`; verify actual deletion and its
  delay after logical expiry. A written timestamp alone does not enable TTL. No live
  TTL policy or cleanup worker is part of Step 11.6.2.

## Steps 11.2–11.8 (implementation status and remaining scope)

1. **11.2 — citizen account data models (implemented):** account/binding/profile,
   assurance and event schemas, strict profile request/response separation, UTC and
   UUID serialization, deterministic unit/security/privacy tests. This supersedes
   the original proposed authentication-boundary assignment to Step 11.2. Step 11.2
   itself added no token verification, repository, middleware, endpoint or workflow.
2. **11.3 — Firebase token verification (implemented):** minimal verified principal,
   official SDK adapter with revocation enabled, strict Bearer parsing, required and
   optional sync dependencies and inclusive five-minute recent-auth helper. Mocked
   unit/security/privacy/HTTP tests pass; the local emulator smoke test verified an
   authenticated account flow and revoked-token rejection. Step 11.4 adds the account
   binding repository; Step 11 master adds explicit account/profile API operations.
   Ordinary reads never bootstrap accounts.
3. **11.4 — citizen account repository (implemented):** typed repository contract,
   fixed-collection Firestore adapter, explicit idempotent initialization, profile
   reads/updates, lifecycle checks and validated public projection.
4. **11.4.4 — repository hardening (implemented):** failure sanitization, ownership and
   corruption handling, optimistic updates, retry-aware mock transaction tests.
   Emulator concurrency and persistence guarantees remain unverified.
5. **11.5 — roles, permissions and access control (implemented):** deny-by-default
   policy, trusted request context, ownership/lifecycle/assurance/recency checks, and
   FastAPI dependencies. Privileged-role provisioning remains deferred.
6. **11.6 and 11.6.2 — simulation and prototype retention (implemented):** fixed
   synthetic outcomes, 24-hour assurance, and approved 30-day event/idempotency
   retention in development/testing with demo mode. Production retention and managed
   TTL remain unresolved. Simulation is not authoritative verification.
7. **11.7 — account lifecycle and session revocation (implemented locally):** deletion
   is request-only with no physical deletion; self-service token revocation reports
   success only after Firebase Admin confirms it. A local emulator smoke test confirmed
   revocation and rejection of the revoked ID token; wider refresh-token/device behavior
   remains unverified.
8. **F09–F10 — Flutter authentication and citizen account integration (implemented
   locally):** Firebase client initialization, email/password registration/login and
   recovery, auth-state/token handling, protected routing, account initialization/read,
   logout/session expiry, and recent-authentication prompts are wired through the
   existing gateway and repository. Flutter widget/unit tests pass, and the local
   emulator smoke test exercised backend account initialization and revocation. Direct
   Flutter UI registration/login, fluent-language review, and hands-on TalkBack/device
   accessibility checks remain outstanding. Preserve plain language `si`, `ta`, `en`,
   voice guidance, large controls, screen-reader labels, accessible confirmation and
   recovery alternatives. Never read sensitive Firestore data directly from mobile.
9. **11.8 — integrated security/privacy verification:** mocked API, auth, authorization,
   privacy and repository tests pass. The local emulator smoke test is not a substitute
   for the required persistence/concurrency/retention scenarios. This source-and-test
   review is not a penetration test or formal audit; no deployment.

Put security/privacy-critical tests in `backend/tests/security/` and
`backend/tests/privacy/`; pure state tests in `unit/`, emulator workflows in
`integration/`. Preserve settings/provider isolation: explicit matching process
emulator hosts, no process-env mutation, no live fallback, no Gemini requests.
No cloud initialization on startup or health checks. Preserve all pre-existing tests.

## Remaining owner decisions before production work

- Firebase email/password and Firebase password recovery are approved. Provider
  configuration, email-enumeration protections, account linking and lost-device or
  assisted recovery remain pending. No phone OTP, federation, MFA or new infrastructure
  is introduced.
- The recent-auth freshness window is approved at 5 minutes. Session revocation is
  self-service and revokes all refresh tokens; client confirmation UX and abuse
  thresholds remain pending. No extra session
  store/device-binding infrastructure is selected here.
- Retention durations by collection, deletion holds, backups, anonymization criteria,
  UID tombstones/recreation and permitted necessary processing versus optional consent.
- Default language and exact accessibility preference options; prototype synthetic
  participant policy so ordinary registration does not accidentally collect real PII.
- Simulation validity is approved at 24 hours. The synthetic outcome catalog is
  `demo_success_v1` and `demo_rejection_v1`; operation IDs are UUIDv4 and retention
  is 30 days in the approved development/testing demo configuration.
- Privileged-role provisioning/review, incident recovery, audit reader separation,
  tamper-evidence design and least-privilege IAM before any privileged workflow ships.
- Future authoritative provider, institutional/legal authorization, evidence standards,
  unique-reference protection, expiry/revocation and service eligibility. These require
  a new review and explicit policy changes; they are not authorized by Step 11.1.
- Future consent/delegation schemas and workflows, authorized representatives and
  restricted support. Denied until explicitly designed and authorized.

No additional infrastructure, dependencies, endpoint implementations, collection
creation, Firebase/Firestore/Gemini operations, deployment or Git publication belongs
to this step. Runtime/container/CI limitations recorded in
[the runtime foundation](backend-runtime-foundation.md) remain unresolved.


## Step 11.3 verification usage and limitations

Use `Depends(required_authentication)` or `Depends(optional_authentication)` from
`app/shared/dependencies/authentication.py` only on future explicitly protected routes.
Override `get_token_verifier` for tests and pass an explicit clock to
`FirebaseTokenVerifier`/`require_recent_authentication`. No production endpoint uses
these dependencies yet; do not infer account authorization from dependency success.
The [architecture](../architecture/authentication-and-identity.md#step-113-implemented-authentication-boundary)
documents the 8 KiB Bearer limit, accepted claims/provider context, safe SDK error
mapping, exact time boundary, emulator restrictions and mock-test limitations.
No new configuration, dependency or infrastructure is introduced.
