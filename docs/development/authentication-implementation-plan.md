# Authentication Implementation Plan and Proposed API Contracts

Step 11.1 documentation only; all routes below are proposals. Stop after this
architecture review and wait for owner approval before Step 11.2. See the
[architecture](../architecture/authentication-and-identity.md),
[threat model](../security/authentication-threat-model.md), and
[data model](../database/citizen-account-data-model.md).

## Minimum prototype API surface

Prefix `/api/v1` follows existing configurable API versioning. Every proposed route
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
- Request: allowlisted `synthetic_fixture_id`, `confirm_simulation=true`; never NIC,
  passport, biometric or uploaded evidence. Fixture must be explicitly labelled
  synthetic and valid for this demonstration, not an arbitrary file/provider path.
- Response 200 for a synchronous deterministic attempt: opaque `attempt_id`, current
  `state`, `evidence_class=simulated`, `assurance_level`, `issued_at?`, `expires_at?`,
  and fixed `SIMULATION_METADATA`, including rejected outcomes. Rejection is a workflow
  outcome, not a transport exception; pending storage exists for safe concurrency.
- Additional errors: 403 `SAFETY_POLICY_DENIED` with existing safe policy reason detail;
  409 current attempt/state conflict; 422 invalid fixture. Privacy: no raw fixture
  data returned, and simulation never authorizes a real transaction.

## Steps 11.2–11.8 (proposed scope; each requires its own authorized task)

1. **11.2 — authentication boundary:** typed verified principal, Firebase verification
   adapter using lazy provider, generic error mapping, revocation and auth-time tests.
   Mock SDK failures, wrong project, malformed tokens, disabled users and expiry.
   Do not introduce login methods or custom tokens without owner method selection.
2. **11.3 — accounts and preferences:** strict schemas, UID binding repository,
   transactional bootstrap, status restrictions, self-read/update contracts. Emulator
   concurrency and two-account ownership tests; synthetic profiles only.
3. **11.4 — authorization enforcement:** deny-by-default permission helpers and
   service ownership checks, account-status enforcement, mass-assignment and IDOR
   security tests. Deny future representative/support workflows until separately built.
4. **11.5 — simulated assurance:** typed provenance/state machine and synthetic adapter,
   expiry/revocation, safe metadata, atomic events and stale-attempt tests. Keep all
   real-world safety prohibitions and zero real evidence collection.
5. **11.6 — lifecycle, sessions and privacy:** recent-auth gate, all-session revocation,
   deletion request/reconciliation, privacy-owned retention and cleanup tests. Approved
   freshness, retention, recovery and recreation decisions are prerequisites. No real
   deletion service may claim completion before cross-system effects are confirmed.
6. **11.7 — Flutter integration:** initialize the existing mobile scaffold within a
   separately approved task, Firebase client flow for approved methods, token header,
   bounded refresh, profile/status display and logout cache clearing. Plain-language
   `si`, `ta`, `en`, voice guidance, large controls, screen-reader labels, accessible
   confirmation and recovery alternatives. Do not read sensitive Firestore directly.
7. **11.8 — integrated security/privacy verification:** mocks and explicitly configured
   local Auth/Firestore emulators, API/error/correlation tests, redaction, denial,
   simulation labels, concurrent state changes and interrupted cleanup. Review threat
   model, accessibility, abuse limits and remaining production blockers; no deployment.

Put security/privacy-critical tests in `backend/tests/security/` and
`backend/tests/privacy/`; pure state tests in `unit/`, emulator workflows in
`integration/`. Preserve settings/provider isolation: explicit matching process
emulator hosts, no process-env mutation, no live fallback, no Gemini requests.
No cloud initialization on startup or health checks. Retain existing 130-test suite.

## Owner decisions required before dependent work

- Sign-in method(s), Firebase provider configuration, account recovery/linking and
  lost-device assistance. Evaluate language support, low literacy, shared devices,
  rural connectivity, phone/SMS availability/cost and enumeration protection. Do not
  silently select phone OTP, passwords, federation, MFA or new infrastructure.
- Recent-auth freshness window, confirmation UX, session revocation policy and abuse
  thresholds. No extra session store/device-binding infrastructure selected here.
- Retention durations by collection, deletion holds, backups, anonymization criteria,
  UID tombstones/recreation and permitted necessary processing versus optional consent.
- Default language and exact accessibility preference options; prototype synthetic
  participant policy so ordinary registration does not accidentally collect real PII.
- Simulation fixture catalog, expiry duration and permitted outcome/retry scenarios.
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
