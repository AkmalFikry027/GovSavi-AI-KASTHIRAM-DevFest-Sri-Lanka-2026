# Citizen Authentication and Identity Architecture

Step 11.1 — proposed design only, pending owner approval. No account services,
endpoints, collections, or Flutter authentication exist as a result of this step.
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
All protected actions additionally require an active account, permission, ownership,
applicable consent, and a permitted safety-policy decision.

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

1. Flutter uses Firebase client SDK authentication with an owner-approved sign-in
   method. No method (phone OTP, email/password, federation, etc.) is selected here.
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
4. Resolve verified UID through a server-owned binding to an opaque internal
   `citizen_id`. Read current account status and server-owned permission assignments.
   Build an immutable request principal containing UID (internal only), citizen ID,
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
The freshness window requires owner approval before high-risk operations ship.
Revocation cannot retract completed requests or data already downloaded.

## Account lifecycle and identifiers

Firebase UID is a provider subject, `citizen_id` is a random application account
identifier, and a future authoritative reference belongs only to protected identity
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
Synthetic assurance must expire under an approved demo policy; unknown/missing expiry
fails closed. Future protected authoritative uniqueness registry design requires
approval before real verification; no raw authoritative reference enters this prototype.

## Authorization and module enforcement

Deny unknown actions and missing permissions. Roles are server-managed permission
bundles independent of assurance:

- Citizen: `account.read_self`, `profile.update_self`, `account.delete_request_self`,
  `session.revoke_self`, `assurance.read_self`, `verification.simulate_self` (demo only).
- Authorized representative (future): narrow delegated permissions on a named
  owner's named resource, purpose, time and action. Require active actor and owner,
  current revocable delegation and consent at each use; no transitive delegation,
  identity approval, or automatic owner impersonation. Absent records mean denial.
- Restricted support operator (future): safe operational status and reviewed recovery
  coordination only, no profile/document browsing, token access, role assignment,
  identity outcomes, or citizen impersonation.
- System administrator: narrowly assigned configuration/account-control operations;
  no wildcard citizen-data permission, document access, or assurance override.
  Privileged assignment requires a separate auditable owner-approved process.

Thin `api/v1` routes use shared dependencies for principal and common checks;
`auth` owns token/session and reauthentication rules; `users` owns status and profile;
resource-owning services enforce permissions and ownership again before storage writes.
`privacy` owns consent, deletion and retention; `delegation` owns scoped grants;
`audit` owns minimal append-oriented security events; `safety` owns AI/content controls.
The existing core `SafetyPolicy` remains the operation-category gate, not an RBAC engine.

Enforcement order: bounded input/header parsing, token verification, account resolution
and status, permission and ownership/delegation, required assurance and eligibility,
consent and explicit transaction approval where applicable, safety-policy enforcement,
then validated service operation and atomic state/event persistence. Consent is not
invented for account operations: define necessary processing notices separately from
optional sharing consent. Unsupported purposes are denied. Recheck state/version
inside consistency-sensitive transactions to prevent time-of-check races.

Firestore Admin access bypasses Security Rules: every backend path including workers
needs explicit authorization. Client rules must deny citizen collections. No direct
Flutter Firestore access, unrestricted administrator reads, or Gemini citizen-record
access. See the [threat model](../security/authentication-threat-model.md),
[data model](../database/citizen-account-data-model.md), and
[implementation/API plan](../development/authentication-implementation-plan.md).
