# Citizen Authentication and Identity Architecture

This architecture records the approved prototype security boundaries. Typed
account/profile/binding/assurance/event models, Firebase token verification, Firestore
repository adapters, deny-by-default authorization, and Step 11 self-service API routes
are implemented locally. Routes use lazy providers and have mocked integration tests;
no live database access, deployment or Flutter authentication implementation is included.
Firestore/Auth emulator behavior and production readiness remain unverified.
The [backend foundation](backend-foundation.md), [privacy rules](../privacy/privacy-by-design.md),
[Firestore principles](../database/firestore-design-principles.md), and
[demo safety policy](../security/demo-mode-safety.md) remain binding.

## Independent security concepts

Authentication establishes control of a Firebase account. Account status determines
whether GovSavi permits that account to operate. Authorization decides whether a
specific actor may perform a specific action on a specific resource. Identity
assurance describes evidence and provenance about a claimed identity. Citizenship
and service eligibility require separate service-specific authoritative evidence;
neither login nor identity assurance proves them. Consent is a recorded, scoped,
revocable permission for a stated processing purpose. Transaction approval is a
fresh, explicit confirmation of one action and its exact content; it cannot be
inferred from consent, login, or AI output.

## Citizen access levels

These describe citizen access contexts, not roles or numeric privilege inheritance.
Ordinary protected actions require an active account, permission, ownership, applicable
consent, and a permitted safety-policy decision; only explicitly documented lifecycle
exceptions (such as an own deletion request) may use a different account status.

- **Level 0 — guest:** unauthenticated context; browse public catalog, knowledge,
  and general journey guidance with local language/accessibility choices. No
  stored guest role. Cannot read citizen records, persist citizen-specific drafts,
  start verification, represent another citizen, or submit transactions.
- **Level 1 — authenticated account:** self-profile read/update and deletion request;
  future own synthetic draft preparation where separately implemented. Identity may
  be unverified, pending, rejected, expired, or revoked. Cannot claim legal identity,
  access another account, assign roles, approve verification, or make real submissions.
- **Level 2 — simulated assurance:** Level 1 operations plus explicitly approved
  synthetic verification and simulated workflows in demo mode. Every simulated
  result carries existing `SIMULATION_METADATA`, including
  `citizen_identity_verified=false` and `official_government_approval=false`.
  Cannot satisfy any authoritative assurance requirement or establish citizenship.
- **Level 3 — future authoritative assurance:** valid evidence from a formally
  authorized provider may satisfy a future service's assurance requirement, with
  independent eligibility, consent, approval, and authorization checks. Unavailable
  in the prototype. Cannot bypass ownership or grant staff privileges; real identity
  verification, submissions, and payments remain denied by current policy even
  for a future Level 3 principal.

## Proposed Flutter-to-FastAPI flow

1. Flutter will use Firebase client SDK email/password authentication and Firebase
   password recovery, as approved for the prototype. Neither flow is implemented here.
   Firebase handles credentials; GovSavi has no password database or custom signer.
2. The client acquires a Firebase ID token and sends it over HTTPS as
   `Authorization: Bearer <ID token>`. Never send refresh tokens, passwords, or
   tokens in URLs to FastAPI. No GovSavi session cookie is proposed.
3. `auth` obtains the existing lazy Firebase provider and verifies using the
   configured project/app and Admin SDK `verify_id_token(..., check_revoked=True)`
   on every protected request. Validate signature, issuer, audience, subject and
   time claims through the SDK. Never accept unsigned emulator tokens outside the
   explicitly isolated emulator configuration. Do not accept Firebase custom tokens
   as ID tokens. Authentication failures are generic 401; provider outages are 503,
   never permission grants.
4. Future account services must resolve verified UID through a server-owned binding to an opaque internal
   `citizen_id`. Read current account status and server-owned permission assignments.
   A future account-aware context will contain UID (internal only), citizen ID,
   effective permissions, status, `auth_time`, and evidence-qualified assurance
   summary. Reject client roles, IDs, status, and authorization flags as authority.
   Signed custom claims are not the account/permission source of truth in this design.
5. The registration bootstrap is the sole exception to requiring an existing
   account: a valid Firebase principal may initialize only its own missing binding.
   Ordinary requests never auto-create or reactivate an account. Retrieve the profile
   through `users`, then authorize each operation and resource before returning it.
6. Flutter lets Firebase refresh expiring tokens and retries authentication at most
   once after a recoverable expiry; do not automatically replay destructive writes.
   Revoked, disabled, deleted, or invalid identities require sign-in/recovery, not
   repeated refresh loops. Fail closed when current status cannot be established.
7. Client logout calls Firebase sign-out, clears account-scoped UI/cache and any
   sensitive offline data, and returns to guest context. This does not invalidate
   a stolen bearer token. The proposed separate all-session revocation action calls
   Firebase Admin revocation, requires recent reauthentication, and then signs the
   local client out. It revokes all Firebase refresh sessions, not one device.

Firebase ID tokens normally last about one hour. Server revocation checking is
required to reject revoked tokens before natural expiry; Firebase disabled-user
checks are included when `check_revoked=True`. See [Firebase session guidance](https://firebase.google.com/docs/auth/admin/manage-sessions)
and [Python verification reference](https://firebase.google.com/docs/reference/admin/python/firebase_admin.auth).
Recent authentication must use verified `auth_time`, never token refresh time `iat`.
The approved freshness window is 5 minutes; enforcement remains future service work.
Revocation cannot retract completed requests or data already downloaded.

## Account lifecycle and identifiers

Firebase UID is a provider subject, `citizen_id` is a random application account
UUIDv4 identifier, and a future authoritative reference belongs only to protected identity
storage. None is interchangeable; no public UID lookup endpoint is proposed.
Registration never requires NIC, passport, biometrics, or document uploads.
Profiles contain only optional preferred display name, language (`si`, `ta`, `en`),
allowlisted accessibility preferences, and server creation/update timestamps.
Account identifier and status are joined from the account, never client-editable.
Do not record diagnoses; preferences describe presentation (text size, contrast,
voice guidance, screen-reader hints). Prototype names and profiles are synthetic.

Allowed transitions (all others denied):

- No account -> `initializing`: `users` atomically reserves a UID binding and random
  account ID after Firebase registration. An interrupted operation is safely retried.
- `initializing` -> `active`: `users` creates minimal profile and initial unverified
  assurance atomically with a lifecycle event. No ordinary access while initializing.
- `active` -> `suspended`: authorized restricted account-control permission or
  deterministic reviewed fraud policy; record a safe reason. No citizen-data access.
- `suspended` -> `active`: authorized review and clearance, never client request alone.
- `active` or `suspended` -> `disabled`: authorized security/account-control service;
  block locally first, then disable/revoke in Firebase with durable retry tracking.
- `disabled` -> `suspended`: authorized recovery review only after Firebase enablement
  is confirmed; separate review is required to restore `active`.
- `active`, `suspended`, or `disabled` -> `deletion_requested`: owner-authenticated,
  recently reauthenticated request, or privacy-controlled assisted recovery if
  Firebase disablement prevents login. Recovery is future scope, never a bypass route.
- `deletion_requested` -> `deleted` or `anonymized`: privacy worker after retention
  review, Firebase deletion/revocation, and idempotent cleanup. Terminal states;
  no automatic restoration, UID rebinding, or account merging.

Deletion requests block ordinary access and permit only a narrow own-status receipt
read and required privacy handling. Suspended accounts may similarly view a safe own
status and request deletion, never protected content. Firebase-disabled users fail
401 before these routes; recovery requires a separately approved process. No public
administration endpoints are proposed. Terminal records retain only approved minimal
anti-recreation/audit metadata; deletion must cover all related documents, not just
one account document. No automatic merges by name, phone, or email; future linking
requires authenticated ownership of both accounts and a separately reviewed policy.

## Identity assurance lifecycle

`identity` owns durable assurance; `verification` owns attempts and evidence
assessment through `integrations/identity_providers/`. `fraud` coordinates duplicate
risk and protected uniqueness checks, never authentication. Proposed states:

- `unverified` -> `pending`: verification service accepts an authorized own request.
- `pending` -> `simulated_verified` or `rejected`: deterministic simulated adapter
  using an allowlisted synthetic fixture only, with demo policy enforced.
- `pending` -> `authoritatively_verified`: future authorized provider and validated
  evidence only; unavailable under current policy.
- Either verified state -> `expired`: identity service at evidence expiry (and
  deny immediately on request-time expiry even before scheduled cleanup).
- `pending` or either verified state -> `revoked`: authorized identity security actor
  upon compromised/invalid evidence; revocation wins over late provider completion.
- `rejected`, `expired`, or `revoked` -> `pending`: new authorized attempt with new
  provenance; no rewriting historical outcomes. No verified-to-verified promotion.

Store evidence class (`none`, `simulated`, `authoritative`), provider and policy
version, attempt ID, server timestamps, expiry, revocation and safe reason codes.
Pending/rejected/expired/revoked evidence grants no effective assurance. A new pending
attempt conservatively removes prior assurance. Completion must match current attempt
and version in a transaction. Citizens may request a workflow, never set its outcome;
support and administrators cannot directly mark someone verified. AI cannot approve.
Synthetic assurance expires 24 hours after issue under the approved prototype policy;
unknown/missing expiry
fails closed. Future protected authoritative uniqueness registry design requires
approval before real verification; no raw authoritative reference enters this prototype.

## Authorization and module enforcement

Deny unknown operations and missing permissions. Step 11.5 implements this permission
vocabulary in `core/security/authorization.py`; permissions are server policy names,
not client claims. `PUBLIC_SERVICE_DISCOVERY` and general `AI_ASSISTANCE` are guest
operations. An authenticated principal without an account may initialize only its
own account. The `citizen` role receives self-profile, personal application, simulated
verification/submission, deletion-request and session-revocation permissions subject
to each rule's account, ownership, assurance, recency and safety requirements.

`authorized_representative`, `restricted_support_operator`, and
`system_administrator` remain stored role vocabulary only. They receive no grants;
unknown or mixed role assignments fail closed. Government-officer, arbitrary support,
representative, real identity, real submission, payment and unauthorized data-transfer
operations are explicitly denied. Assurance never grants a role or broadens a role's
permissions. The exact operation matrix and conditions are in the
[citizen account model](../database/citizen-account-data-model.md#step-115-authorization-policy).

## Step 11.6 synthetic verification

The local workflow accepts only the fixed scenario selectors `demo_success_v1` and
`demo_rejection_v1`. They choose deterministic outcomes and do not describe or match
real people. Requests contain a UUIDv4 operation ID, one catalog selector and
`confirm_simulation=true`; strict schemas reject additional fields. No identity
attributes, document content, client UID, result, provenance or timestamps are
accepted. The provider is synchronous and local, with no network, government data,
document processing or AI access.

The service resolves the verified principal through the UID binding, checks account
ownership, active status, citizen-only simulated verification permission, five-minute
recent authentication and demo-mode safety policy. The repository repeats
authorization against account and binding records read in the transaction. It
commits the assurance record, append-only events and operation result together, with
all reads before writes. A stable account-scoped hash of the operation UUID indexes
its result; identical retries do not extend expiry, while changed scenario reuse
conflicts. Replay requires current authorization and reports whether historical
success remains effective now.

An accepted outcome grants Level 2 simulated assurance for exactly 24 hours, using
server time, the `synthetic_demo` provider and fixed `SIMULATION_METADATA`. A rejected
outcome grants no assurance. A currently valid assurance cannot be renewed or
replaced; after expiry the repository records expiry before another attempt.
Revocation remains unavailable to ordinary callers. Expiration checks still deny at
the exact boundary without requiring a cleanup job.

The response carries only the operation ID, simulated outcome, current-effectiveness
flag, optional validity timestamps and the existing simulation disclaimer. It does
not expose account IDs, UIDs, event records, scenario data or internal assurance
metadata. A production route has not been added.

The owner has approved **prototype-only** retention of 30 days for verification events
and 30 days for idempotency records. Settings are
`DEMO_VERIFICATION_EVENT_RETENTION_DAYS=30` and
`DEMO_VERIFICATION_IDEMPOTENCY_RETENTION_DAYS=30`. Both must be present and equal to
30; missing values fail closed, and any other value is rejected. The dependency
supplies both periods only in development/testing while demo mode is enabled. Staging
and production cannot configure or use these prototype periods. Production retention
remains unapproved. This policy does not set retention for other data categories.

The server writes native UTC `retention_until` timestamps 30 days after record
creation. Assurance expiry is separate and remains exactly 24 hours after successful
issuance. Duplicate requests and transaction retries preserve the original timestamps.
The intended future Firestore TTL collection groups are `verification_events` and
`verification_operations`, using `retention_until` for both. No live TTL policy or
cleanup worker is configured. Logical idempotency expiry rejects a still-present
operation record after its deadline; TTL physical deletion may happen later. After
physical deletion, a UUIDv4 alone cannot establish the request's original age, so that
operation ID may be accepted again and replay protection is no longer claimed. Stronger
protection would require separately approved signed operation tokens or a retained
identifier design; neither is implemented.

Step 11.8 must verify emulator TTL configuration and delayed deletion behavior as well
as concurrent retries, expiry, and authorization scenarios. Local transaction doubles
do not verify Firestore TTL or physical deletion.

Future thin `api/v1` routes use shared dependencies for principal/account context and
common checks; `require_permission(Permission...)` is opt-in, not global.
`auth` owns token/session and reauthentication rules; `users` owns status and profile;
resource-owning services enforce permissions and ownership again before storage writes.
Resource-bound permissions such as application persistence/submission are evaluated
after the owning service loads a validated resource and obtains its owner; a generic
route dependency without that server-side owner intentionally denies those operations.
`privacy` owns consent, deletion and retention; `delegation` owns scoped grants;
`audit` owns minimal append-oriented security events; `safety` owns AI/content controls.
The existing core `SafetyPolicy` remains the operation-category gate, not an RBAC engine.

Policy evaluation fails closed across authentication, initialized account, active
lifecycle, exact citizen role, ownership, effective assurance expiry/revocation,
recent verified `auth_time` and the existing `SafetyPolicy`. Fresh authentication or
one allowed policy layer cannot override another denial. Consent and explicit action
approval remain workflow requirements, not implied by this policy. Consent is not
invented for account operations: define necessary processing notices separately from
optional sharing consent. Unsupported purposes are denied. Recheck state/version
inside consistency-sensitive transactions to prevent time-of-check races.

## Step 11.5 authorization implementation

`AuthorizationContext` is created only from the optional verified Firebase principal
and, when present, `CitizenRepository.get_self(uid)` records. It contains no raw token
or full Firebase claims and hides UID, citizen ID, roles and assurance from its repr.
The account factory checks binding/principal UID and account/profile/assurance ID
consistency. A guest, authenticated-but-uninitialized principal and citizen account
are distinct contexts; repository/provider errors remain 503 and never become guest.

`AuthorizationPolicy.evaluate()` returns an immutable allow/deny decision with a
stable `DecisionCode`; `require()` maps absent/stale required authentication to 401,
other authorization denials to generic 403, and safety denials through the existing
`OperationDeniedError` contract. Rules use the existing `AccountRole`, `AccountStatus`,
`IdentityAssurance`, recent-auth helper and `SafetyPolicy`; no parallel role, lifecycle
or safety vocabulary is created. Simulated submission requires unexpired, unrevoked,
Level 2 simulated assurance and a server-validated owner ID. The exact expiry boundary
is denied (`expires_at <= now`). Real verification, submissions, payment and citizen
data transfer remain denied regardless of role or assurance.

FastAPI enforcement dependencies are opt-in. The synchronous authorization-context
dependency resolves a UID binding in FastAPI's worker thread pool. Future async route
handlers must not directly call synchronous repository methods; use a synchronous
path operation or explicitly offload that work. Mutation services must recheck current
ownership, lifecycle, version and any required assurance within their transaction.
An authorization decision alone does not establish consent, eligibility, application
version approval, explicit transaction approval or completion of a future workflow.

Firestore Admin access bypasses Security Rules: every backend path including workers
needs explicit authorization. Client rules must deny citizen collections. No direct
Flutter Firestore access, unrestricted administrator reads, or Gemini citizen-record
access. See the [threat model](../security/authentication-threat-model.md),
[data model](../database/citizen-account-data-model.md), and
[implementation/API plan](../development/authentication-implementation-plan.md).


## Step 11.2 model boundary

[ADR 0002](../decisions/0002-separate-account-authentication-and-identity-assurance.md)
records the approved parameters. The [data model](../database/citizen-account-data-model.md#implemented-python-models-step-112)
lists implemented classes and serialization rules. Account roles are stored as
server-owned role bundles in the documented `permission_assignments` field; enums
for future roles do not enable representative/support access. Public profile DTOs
exclude bindings, account IDs, roles and identity state. No registration or identity
mutation API schema exists in this step. The existing safety policy is unchanged.

The earlier roadmap assigned token verification to Step 11.2. The owner's explicit
Step 11.2 request supersedes that numbering: this step implements data models only.
Step 11.3 is now owner-authorized and implements only the token boundary below.
Account initialization/repositories and authorization remain separate future work.
No Step 11.2 model validates a Firebase token or authorizes an actor.


## Step 11.3 implemented authentication boundary

- `app/modules/auth/models.py`: immutable `AuthenticatedPrincipal` with only verified
  `firebase_uid`, `issued_at`, `expires_at`, `auth_time` (native UTC datetimes), and
  `sign_in_provider`. UID is omitted from repr. No raw token, personal contact fields,
  complete claims dictionary, citizen ID, account status, roles or assurance is retained.
- `app/modules/auth/bearer.py`: `extract_bearer_token(request)` reads only Authorization.
  Absent header returns None; empty, duplicate, unsupported, comma-combined, whitespace-
  ambiguous, non-ASCII and malformed supplied values raise generic 401. Scheme is
  case-insensitive; ASCII space separators are supported. Token maximum is 8192 ASCII
  bytes, header maximum 8199 bytes; excess input is rejected without echoing it.
  This fixed defensive bound is not a new environment setting. Explicit query keys
  `access_token`, `id_token` and `token` are rejected even on optional routes; body,
  cookie and custom-header values are not read as authentication credentials or
  forwarded to the verifier. Authorization is the sole supported credential channel.
- `app/integrations/firebase/verification.py`: calls the installed official
  `firebase_admin.auth.verify_id_token` with the existing provider's app,
  `check_revoked=True`, `clock_skew_seconds=0`. No alternate Firebase app or JWT
  cryptography is introduced. The SDK handles authenticity/signature/issuer/audience
  and revocation/disabled-user checks; no unverified decode is used by GovSavi.
- `app/modules/auth/service.py`: `FirebaseTokenVerifier(provider, clock=...)` lazily
  obtains that app on every verify call, then validates the SDK result and projects
  the principal. No positive authentication cache exists. `uid` must be nonblank,
  <=128 characters and equal `sub`; `aud` and `iss` must match the app's project.
  NumericDates must be nonnegative integer seconds (not bool, float or string), valid
  dates, with `auth_time <= iat <= now < exp` and `iat < exp`. No expiry extension or
  future-time tolerance is added. Only the approved `password` provider is accepted;
  custom/federated/anonymous contexts and tenant-bearing tokens are unsupported.
  Those are validation restrictions for the approved prototype, not proof of identity.
  Custom authorization/identity claims and unrelated personal fields are ignored.
- `app/shared/dependencies/authentication.py`: synchronous `get_token_verifier`,
  `required_authentication`, `optional_authentication`. The existing app-scoped provider
  dependency is reused; SDK work runs in FastAPI's worker threadpool. Optional returns
  None only when Authorization is absent; a supplied invalid header/token never falls
  back to guest. Required rejects absent credentials. No token is accepted from an
  alternate source. Dependencies are opt-in and not registered globally; health stays
  public and does not request a Firebase app, even if its caller sends invalid credentials.

Known invalid/expired/revoked tokens, disabled users, deleted/missing users and invalid
required claims map to the same `AuthenticationRequiredError` (401 plus
`WWW-Authenticate: Bearer`). SDK `CertificateFetchError` and other typed Firebase
infrastructure errors, Google credential/transport errors and provider configuration
failures map to `ServiceUnavailableError` (503). Unexpected programming exceptions
continue through existing generic `INTERNAL_ERROR` handling (500). SDK text is never
copied into public exceptions or logs; the existing safe error envelope and generated
request correlation IDs are preserved. There are no auth-specific logs or audit writes,
and Firebase UID is never added to HTTP completion logs.

`require_recent_authentication(principal, clock=...)` revalidates the principal,
requires a still-valid token and accepts `0 <= now - auth_time <= 5 minutes` inclusive.
Exactly 300 seconds passes; even one microsecond beyond fails. Refreshed `iat` does
not reset `auth_time`. Missing, invalid, naive or future authentication timestamps
are rejected. Clocks are injectable aware UTC values for deterministic tests; invalid
clock configuration remains an internal failure. This helper is not attached to any
business route and does not imply MFA, citizen eligibility or authoritative identity.

Provider isolation is unchanged: test processes require explicitly configured emulator
hosts matching validated settings, staging/production reject emulators, process hosts
must remain immutable and failures never retry against live services. Emulator-specific
unsigned behavior exists only inside the SDK under that explicitly isolated configuration;
there is no application development bypass. Providers/certificates may use their normal
SDK caches, but every authentication request still performs the revocation-enabled call.

All tests use synthetic tokens and mock the SDK verification boundary. They verify
adapter arguments, claim validation, dependencies, safe errors/logging, threadpool
execution, concurrency and environment denial, not real Firebase cryptography, IAM,
emulator end-to-end behavior or deployed availability. No live cloud call or real
credential is needed. Future binding lookup, account status, permissions, ownership,
consent, safety enforcement and identity assurance remain independently required before
any citizen-data operation. The principal alone grants no GovSavi account access.
