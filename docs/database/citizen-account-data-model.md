# Citizen Account Data Model

Step 11.1 collection design with Step 11.2 typed Python models implemented.
No repositories, collections, rules, indexes or live services are created.
Follow [Firestore principles](firestore-design-principles.md) and the
[authentication architecture](../architecture/authentication-and-identity.md).

## Shared rules

All documents have `schema_version=1` and server-owned timestamps. Random UUIDs
are opaque identifiers, never proof of access. No names, contact values, identity
numbers or credentials in document IDs. Relationships use internal `citizen_id`.
All collections are backend-only with default-deny mobile rules. Firebase Admin
bypasses those rules: repositories must receive an authorized service context.
Account owners have only the filtered API reads below; no direct Firestore writes.
System administrators have no implicit data-read permission. No bearer/refresh
tokens, raw identity documents, biometrics, free-text evidence or real citizen data.
Every query must be bounded and ownership-scoped; no client-controlled query filters.

Retention periods, deletion holds, backup handling, region and encryption/key
management require owner/privacy approval before persistence implementation. No
indefinite retention by default. Proposed `retention_until` supports controlled
cleanup, not an assumption that TTL is immediate or a substitute for authorization.
Sensitive fields and unnecessary large fields must be exempted from indexing.
Below are required query shapes for planning; actual composite index definitions
must be emulator-tested with implemented queries before deployment.

## Citizen accounts — `citizen_accounts/{citizen_id}`

- Purpose/owner: `users` owns lifecycle and canonical account authorization state.
- Fields: `citizen_id`, `status`, `created_at`, `updated_at`, `version`,
  `deletion_request_id?`, `deletion_requested_at?`, `deletion_completed_at?`, `cleanup_state?`,
  `firebase_sync_state?`, `schema_version`. Sync state uses enumerated codes only.
- Permissions: own filtered status read; writes only lifecycle service and approved
  security/privacy workflows. No client roles/status changes. Server-managed roles
  use a restricted `permission_assignments` field, omitted from public responses;
  initial citizen permissions only. Privileged assignment workflow is future scope.
- Classification/retention: confidential account/security metadata. Remove eligible
  fields on deletion, retain a minimal terminal tombstone only under approved policy.
- Indexes: direct ID reads; `(status, updated_at)` for bounded cleanup/reconciliation.
- Validation: known state and allowed transition, expected version, authenticated UID
  binding, immutable ID, server times, no arbitrary permission assignments.

## UID bindings — `firebase_uid_bindings/{firebase_uid}`

- Supporting collection necessary for atomic one-to-one provider mapping; not a
  citizen profile. `users` owns it; UID is an exact Firebase subject, not a public ID.
- Fields: `citizen_id`, `created_at`, `schema_version`; configured project isolation
  is mandatory. No email/phone/name matching.
- Permissions: backend exact lookup only; no citizen/list/support access. Only
  bootstrap transaction creates it. No client-supplied UID is used as authority.
- Classification/retention: restricted linkable identifier; protect storage access,
  exclude fields from indexes, delete or retain minimal tombstone only as approved
  for deletion/recreation policy. Never silently rebind a terminal account.
- Indexes/validation: direct UID lookup only; verified token UID must match key,
  target account must be created consistently and mapping immutable.

## Citizen profiles — `citizen_profiles/{citizen_id}`

- Purpose/owner: `users` owns presentation preferences, separate from security state.
- Fields: `preferred_display_name?`, `preferred_language`,
  `accessibility_preferences` (allowlisted presentation options), `created_at`,
  `updated_at`, `version`, `schema_version`. ID links the account.
- Permissions: own active-account read/update of preference fields only, through API;
  lifecycle service initializes; privacy service removes. Support/admin cannot browse.
- Classification/retention: confidential personal preferences, synthetic only here;
  remove with deletion, no copying names into events.
- Indexes: direct ID lookup only; exempt display name and preferences from indexes.
- Validation: strict field allowlist, bounded display name (proposed 80 characters),
  language `si|ta|en`, bounded preference enums/booleans; no diagnoses or free-text
  accessibility history; immutable created time and server-generated updated time.

## Identity assurance — `identity_assurance/{citizen_id}`

- Purpose/owner: `identity` owns current effective evidence state.
- Fields: `state`, `evidence_class`, `assurance_level`, `current_attempt_id?`,
  `provider_code?`, `provider_version?`, `policy_version`, `issued_at?`, `expires_at?`,
  `revoked_at?`, `reason_code?`, `updated_at`, `version`, `schema_version`.
  Future protected authoritative reference is absent in prototype, not a NIC field.
- Permissions: own sanitized status/provenance summary read; only identity service
  writes validated transitions. No citizen/support/admin outcome mutation.
- Classification/retention: restricted assurance metadata; delete eligible state
  with account; retain only approved pseudonymous event history.
- Indexes: direct ID; `(state, expires_at)` for expiry sweeps.
- Validation: state/evidence/level consistency (simulated never authoritative), current
  attempt/version check, server provenance, bounded expiry, revocation precedence.
  Read-time expiry denial remains required even if sweep is delayed.

## Verification events — `verification_events/{event_id}`

- Purpose/owner: `verification` owns append-only attempt history. Random event ID;
  stable random `attempt_id` correlates bounded workflow events.
- Fields: `citizen_id`, `attempt_id`, `event_type`, `from_state`, `to_state`,
  `provider_code`, `policy_version`, `evidence_class`, `reason_code?`, `occurred_at`,
  `actor_ref`, `request_id?`, `retention_until`, `schema_version`.
- Permissions: verification service appends through authorized workflow; identity
  service consumes validated outcomes; citizen sees only filtered current summary.
  Restricted audit investigation permission may read necessary events, never broad
  support/admin access. No event edits by clients.
- Classification/retention: restricted pseudonymous security history; short approved
  retention, deletion removes eligible linkability. No fixture payload or raw evidence.
- Indexes: `(citizen_id, occurred_at)` and `(attempt_id, occurred_at)`.
- Validation: known event/reason/provider, actor authorization, current attempt,
  consistent monotonic transition; retry deduplication key prevents duplicate outcomes.

## Verification operation results — `verification_operations/{key}`

- Purpose/owner: private idempotency record owned by `verification`; one historical
  outcome per citizen and client-generated UUIDv4 operation ID.
- Document ID: `v1_` plus lowercase SHA-256 of `citizen_id:operation_id`; this prevents
  cross-account lookup collisions without storing a raw composite key in the path.
- Fields: validated verification event fields plus `operation_id`, approved
  `scenario_id`, deterministic outcome and optional simulated issue/expiry timestamps.
  It stores no fixture payload or identity evidence.
- Writes: created atomically with event(s) and assurance. Identical retries do not
  extend validity; changed scenario reuse conflicts. Replay always checks current
  principal, account, authorization and current assurance before returning a historical
  outcome.
- Retention: owner-approved prototype period is 30 days for events and separately
  30 days for operation results. Validated settings are
  `DEMO_VERIFICATION_EVENT_RETENTION_DAYS` and
  `DEMO_VERIFICATION_IDEMPOTENCY_RETENTION_DAYS`; both must equal 30 in
  development/testing with demo mode enabled. Missing values fail closed. Staging and
  production cannot configure these prototype settings; production retention remains
  unresolved.
- TTL readiness: intended Firestore collection groups are `verification_events` and
  `verification_operations`, each using native UTC `retention_until`. TTL must be
  configured and verified separately. Its physical deletion can lag the deadline;
  writing the field alone does not delete a document. Operation records are logically
  expired at the deadline and cannot be replayed while still present. After TTL
  physically deletes one, its UUIDv4 may be reused because no original request-age
  proof remains. No indefinite identifier retention is added.

## Account lifecycle events — `account_lifecycle_events/{event_id}`

- Purpose/owner: `users` records append-oriented state history; random event ID.
- Fields: `citizen_id`, `from_state`, `to_state`, `reason_code`, `actor_ref`,
  `account_version`, `occurred_at`, `request_id?`, `retention_until`, `schema_version`.
- Permissions: lifecycle service appends atomically with state; narrowly authorized
  privacy/security investigators read minimized records, no general citizen list API.
- Classification/retention: confidential pseudonymous history; approved minimal
  retention separate from profile, anonymize eligible links on deletion.
- Indexes: `(citizen_id, occurred_at)`; no free-text fields indexed.
- Validation: allowed actor/transition and expected version, no raw personal details.

## Future delegation — `delegations/{delegation_id}`

- Purpose/owner: `delegation` manages assistance; random ID. Not instantiated in prototype.
- Fields: `owner_citizen_id`, `representative_citizen_id`, `resource_scope`,
  `permissions`, `purpose_code`, `consent_reference`, `notice_version`, `status`,
  `valid_from`, `expires_at`, `revoked_at?`, `created_at`, `version`, `schema_version`.
- Permissions: owner manages grants with recent authentication via future service;
  representative reads only effective own grant summary; neither edits storage.
  Support/admin cannot create grants or impersonate citizens.
- Classification/retention: restricted relationship/consent data. Expiry or revocation
  denies immediately; retain minimum approved history, clean up on owner deletion.
- Indexes: `(owner_citizen_id, status)` and `(representative_citizen_id, status)`.
- Validation: distinct active parties, explicit granular consent, allowlisted scope,
  finite expiry, no onward grants or identity-approval permissions; atomic revoke/version.
  Consent records remain owned by `privacy`; their detailed schema is a future prerequisite.

## Security audit — `security_audit_events/{event_id}`

- Purpose/owner: `audit` owns minimized append-oriented security records; random ID.
- Fields: pseudonymous `actor_ref?`, `subject_ref?`, `action_code`, `outcome_code`,
  `reason_code?`, `occurred_at`, `request_id?`, `policy_version`, `retention_until`,
  `schema_version`. No UID, name, token, IP by default, or raw request body.
- Permissions: authorized services append; dedicated scoped audit readers investigate;
  no ordinary citizen/support/admin browsing, no routine update/delete permissions.
  Controlled retention worker alone removes eligible records.
- Classification/retention: restricted, still potentially linkable metadata; approved
  separate retention/hold policy, destroy eligible linkage on deletion.
- Indexes: `(subject_ref, occurred_at)` and `(action_code, occurred_at)` for scoped
  investigations; request ID equality index only if operationally justified.
- Validation: enumerated events, bounded actor refs, authorized emitter, server time,
  sanitized correlation ID, no arbitrary metadata maps. Firestore append convention
  alone is not tamper evidence against privileged IAM actors; production integrity
  design and independent review remain unresolved.

## Consistency and deletion

Bootstrap transaction checks UID binding absence and creates binding, account,
profile, unverified assurance and lifecycle/audit events together, or returns the
existing own active account on retry. A transaction may move initializing to active
within the same commit. Concurrent requests must resolve to exactly one citizen ID.
Profile updates use expected versions; account/assurance transitions atomically check
current state/version, update it and append deterministic retry-safe events. A future
protected authoritative uniqueness registry must be claimed in the same identity
transaction, coordinated by `fraud`; it cannot use raw identity numbers as keys.

Never call Firebase Auth or external providers inside a Firestore transaction, which
may retry. Firebase disable/delete/revoke cannot be atomic with Firestore. Persist a
blocked lifecycle state and durable reconciliation intent first; perform the external
operation after commit, then mark completion idempotently. Failure leaves access
blocked and work retryable, not restored. The session-revocation endpoint reports
success only after Firebase confirmation. Concurrent in-flight requests still need
state/version checks immediately before sensitive commits.

Deletion traverses profiles, assurance, bindings, events and future delegations;
Firestore document deletion is not cascading. Retryable privacy-owned cleanup handles
Firebase user deletion separately, retention exceptions, audit pseudonymization and
backup expiry. No terminal success until required cleanup is confirmed; partial
failure stays `deletion_requested`. Recovery, recreation/tombstone duration and
production retention cannot be enabled until owner decisions are recorded.


## Implemented Python models (Step 11.2)

- `app/shared/schemas/domain.py`: `CitizenID` (UUIDv4), opaque strict `FirebaseUID`,
  `SupportedLanguage`, `AccountStatus`, `AccountRole`, `AssuranceStatus`,
  `VerificationProvenance`, `UTCTimestamp`, safe `ReasonCode`, and `DomainModel`.
  Approved constants: `SIMULATION_VALIDITY` = 24 hours and
  `REAUTHENTICATION_FRESHNESS` = 5 minutes. Constants grant no permission.
- `app/modules/users/models.py`: `CitizenAccount`, `FirebaseUIDBinding`,
  `AccessibilityPreferences`, `CitizenProfile`. Binding remains owned by `users`,
  not a duplicate auth repository. UID is stored separately from account ID; no
  provider field is needed in the existing binding design. Firebase email/password
  is the approved authentication method, not a citizen identity attribute.
- `app/modules/users/schemas.py`: `ProfileResponse`, `ProfileUpdateRequest`.
- `app/modules/users/events.py`: `AccountLifecycleEvent`.
- `app/modules/identity/models.py`: `IdentityAssurance` with explicitly timestamped
  `simulated(citizen_id=..., attempt_id=..., at=...)` construction.
- `app/modules/verification/models.py`: `VerificationEvent`, `VerificationEventType`.
  No audit service, verification adapter or workflow is implemented.

### Public and internal separation

All account security fields, bindings, identity provenance and events are internal.
`permission_assignments` contains immutable `AccountRole` bundles using values
`citizen`, `authorized_representative`, `restricted_support_operator`, and
`system_administrator`. Only `citizen` is assigned by default. Guest is never a stored
role. Future-role enum values document vocabulary, not implemented permissions or
representative access. Step 11.5 grants no permissions to those roles. A privileged
internal record still needs an authorized service assignment; model construction
does not authorize it.

`ProfileResponse.from_profile()` projects only display name, language, accessibility
preferences, server timestamps and optimistic version. It excludes `citizen_id`,
Firebase UID, roles, account status, assurance and schema version. Profile responses
are returned by `CitizenAccountService` only after active-account checks for reads
and writes.
No client-facing account creation/role/assurance mutation schemas are added.

### Validation rules

All models forbid unknown fields, validate defaults, hide input values in the rendered
validation error and are frozen. Nested preference and simulation models are also
frozen; role sets are `frozenset` values. UUIDv4 account IDs default to server-side
`uuid4()` on account construction; other records require an explicit account ID.
The string Firebase UID is nonblank and at most 128 characters; it is opaque,
not coerced to a UUID or stripped/normalized. Display names are optional, nonblank
when present, at most 80 Unicode characters and never ASCII-restricted. The model
cannot prove that a name is synthetic; callers must enforce synthetic-only use.
Language is explicitly required for stored profiles; no default UI language is selected.

Accessibility preferences are strict booleans: `larger_text`, `high_contrast`,
`voice_guidance`, `screen_reader_hints`; all default false until selected. These follow
the existing presentation categories; simplified navigation and diagnoses are not
invented as new stored fields. Detailed accessible UX remains a future design task.

Timestamps accept aware datetime/ISO 8601 values only, normalize offsets to UTC and
reject naive or numeric timestamps. Creation must not follow update; deletion request
and completion timestamps must be ordered and consistent with deletion states.
Schema version is exactly integer 1 (not boolean); optimistic versions are positive
strict integers. Cleanup/reconciliation flags remain deferred rather than inventing
unapproved enums. Deletion model states do not perform or promise actual deletion.

`ProfileUpdateRequest` requires `expected_version` and at least one preference.
Name may explicitly be null to clear it; language and accessibility cannot be null.
Empty accessibility patches and unknown/nested extra fields are rejected. Security
fields, IDs, server timestamps and provenance cannot be supplied. Future patch
handlers must use `model_dump(exclude_unset=True)` recursively: omitted preferences
remain unchanged, including individual booleans. No update service is implemented.

Assurance defaults to `unverified`, evidence `none`, assurance level 0 and no attempt,
provider, timestamps or simulation metadata. All other prototype states require
simulated evidence, an attempt ID, allowlisted `synthetic_demo` provider/version and
fixed `SimulationMetadata`. Simulated issuance/expiry must occur together and differ
by exactly 24 hours; accepted evidence requires issuance, expiry and level 2. Expired,
rejected, pending and revoked records have level 0. Only revoked state accepts/requires
a revocation time; rejected/expired/revoked outcomes require a safe reason code.
Expired records cannot precede expiry; accepted records cannot have an update at or
after expiry. Read-time expiry denial still belongs to services, not a wall-clock
validator that would prevent loading historical records. Authoritative state,
authoritative provenance and level 3 are rejected by the prototype record model.
No factory or request schema can construct authoritative evidence.

Lifecycle events validate the Step 11.1 permitted source/target pairs, including
initial creation and terminal-state denial. Verification events validate simulated
transition pairs and event-type/target consistency; authoritative transitions are
unavailable. Actor references are opaque internal UUIDv4 references, not arbitrary
text/contact identifiers. Reasons are enumerated safe codes, never free-text payloads.
Optional request IDs are UUIDs. `retention_until` is optional pending policy and, if
explicitly supplied, cannot precede the event; no retention interval is inferred.
Future persistence must refuse to silently interpret missing retention as indefinite.
The remaining planned event fields and minimal schema are described above; no
unrestricted metadata map or secrets field is allowed.

### Serialization and future guarantees

`model_dump_json()` or `model_dump(mode="json")` emits JSON-safe UUID strings,
UTC ISO timestamps and enum values. `to_firestore()` emits canonical UUID strings,
string enum values, sorted arrays for role sets and native aware UTC datetime values
(including nested values). `model_validate()` loads that persistence mapping;
`model_validate_json()` loads API JSON. No Firestore SDK or network call is needed.
Database serialization of an internal record is never an API response projection.

Models validate a snapshot, not history, caller authority or resource ownership.
Use validated constructors/`model_validate`; Pydantic's trusted `model_construct` and
`model_copy(update=...)` bypass validation and must not handle untrusted input or
persistence writes. Future services must reconstruct and validate complete changed
records, enforce account status/ownership/roles, use the existing sanitized API error
contract (never expose raw ValidationError inputs), and enforce the unchanged demo
safety policy, consent, recent verified authentication and request-time expiry.
A successful Firebase login still proves neither identity nor citizenship.

The Step 11.4 repository enforces unique UID bindings, binding ownership, immutable
IDs, atomic account/profile/assurance initialization, optimistic profile versions and
append-only initialization events in transactions.
Separate Firebase effects require durable reconciliation. Model validation alone
cannot prevent duplicate accounts or races, authorize actors, grant roles, clear
fraud risk, enforce retention or prove deletion. No retention periods, production
integration requirements, cloud resources or endpoints are introduced.


### Step 11.2 validation evidence

The full local suite passes 277 tests: 130 existing plus 147 new deterministic
unit/security/privacy cases. Tests cover model defaults, strict privileged-field
rejection, Unicode and language handling, timestamp/expiry/revocation consistency,
allowed and invalid event transitions, public projection and persistence/JSON
round trips. Ruff lint/format, Mypy app, pip check, scaffold and diff validation pass.
No cloud access or container rebuild is needed for these model-only tests.


## Step 11.3 authentication handoff

`auth.AuthenticatedPrincipal` now represents verified Firebase subject/time/provider
claims only; see [the implemented boundary](../architecture/authentication-and-identity.md#step-113-implemented-authentication-boundary).
It deliberately has no `citizen_id`, roles, account status or assurance. No binding is
retrieved or initialized during token verification. The future `users` repository must
resolve the verified UID, enforce atomic ownership/uniqueness and construct a separately
authorized account context. Existing Step 11.2 model code and serialization are unchanged.

## Step 11.4 repositories and account services

`modules/users/repository.py` defines the typed internal persistence contract and
`AccountRecords`; `modules/users/firestore_repository.py` is the only implementation
that knows fixed collection names, document references, snapshots or transactions.
`modules/users/service.py` accepts only an `AuthenticatedPrincipal`, resolves the
UID binding, verifies all record ownership links, requires `active` status for normal
self-profile reads/writes, and projects only `ProfileResponse`. Dependency factories
are ordinary `def` functions and remain lazy. Future routes that invoke synchronous
repository/service methods must use synchronous path operations or explicitly offload
the work from an async operation; constructing the dependency alone does not move
later service calls to FastAPI's thread pool. The lazy application-scoped provider is
reused; this step adds no routes and does no startup database work.

Collections follow the approved names. Account, profile, assurance and
lifecycle-event document IDs are canonical lowercase UUIDv4 strings. UID binding
IDs are `v1_` followed by the lowercase hexadecimal SHA-256 digest of the exact
validated Firebase UID UTF-8 bytes; this fixed 67-character key prevents path
characters from affecting references and reveals neither email nor phone. The
binding record retains the UID internally and is checked against its deterministic
reference. Stored model identifiers are checked against requested references; missing,
malformed, unsupported-version or inconsistent records fail closed without repair.
Firestore serialization stores UUIDs as canonical strings, enums as values, role
sets as sorted arrays, and aware timestamps as native UTC `datetime` values.

Initialization derives UID solely from the verified principal and allocates a UUIDv4
account ID, event IDs and UTC operation time before entering the retryable callback.
The callback reads the deterministic binding first; when present it reads and validates
all linked records and permits return only for an active account. When absent, it
uses create-only writes for the account, binding, default profile, unverified assurance
and two initialization lifecycle events (`None` to `initializing`, then
`initializing` to `active`). All transaction reads finish before writes. The SDK
retries `Aborted` transactions; stable values make retries deterministic, and create
preconditions prevent overwriting records. A retry sees the committed binding and
returns that same account. Missing linked records or any inconsistency are server
failures, never triggers to make a replacement account. This is transaction-level
idempotency only: exactly-once external side effects are not claimed, and no external
effects are performed here.

Profile patches require `expected_version`; omitted fields stay unchanged and an
explicit null clears only the optional display name. Accessibility changes merge only
specified nested booleans. The merged complete profile is revalidated, the server
sets `updated_at` and increments the version, and a transaction checks the active
account and expected version before writing. Conflicting versions return a safe 409.
Only fields allowed by `ProfileUpdateRequest` are writable; account identifiers,
bindings, role/status, assurance, provenance and timestamps are absent from that
request model.

The adapter maps Firestore API/auth/retry failures to generic service-unavailable
errors, create conflicts to a generic conflict, missing ordinary bindings/records to
not-found where appropriate, and malformed stored data to service unavailable. Raw
SDK messages, snapshots, paths and identifiers are never returned or logged. Mock
transaction tests use snapshot isolation, optimistic commit contention, create-only
preconditions and retry callbacks to exercise adapter behavior. They do not establish
real Firestore concurrency/atomicity or SDK wire behavior. The tests cover concurrent
UID initialization, stable retry data, rollback on precommit failure, duplicate create
protection, ownership/schema corruption, inactive mutations, and competing profile
versions. Step 11.8 must run emulator integration tests for concurrent UID
initialization, atomic rollback/create preconditions, optimistic profile updates, SDK
retry exhaustion, and persisted native timestamp/UUID round trips.

## Step 11.5 authorization policy

`core/security/authorization.py` defines `Permission`, `AuthorizationActorType`,
`AuthorizationContext`, `AuthorizationDecision`, `DecisionCode` and
`AuthorizationPolicy`. `shared/dependencies/authorization.py` builds a guest,
authenticated-uninitialized, or citizen context from the verified principal and
`CitizenRepository.get_self`; it exposes opt-in `require_permission(...)` and
active-citizen enforcement. Contexts are not request schemas. Principal UID, roles,
account ID and assurance are hidden from context `repr` and omitted from public route
responses. The repository remains the only source of account and assurance state;
Firebase custom claims are ignored as GovSavi authorization authority.

| Context or role | Permission operations | Additional requirements |
|---|---|---|
| Guest | `public.service_discovery`, `ai.general_assistance` | Existing safety policy; assistance is general and has no citizen record access |
| Authenticated, no account | `account.initialize_self` | Verified Firebase principal; an existing inactive account is denied |
| Active `citizen` | `profile.read_self`, `profile.update_self`, `application.prepare_self`, `application.persist_self`, `identity.verify_simulated_self`, `application.submit_simulated_self`, `account.request_deletion_self`, `session.revoke_self` | Active status and exact citizen role; resource owner, assurance, recent authentication and safety checks apply per operation |
| Suspended `citizen` | `account.request_deletion_self` | Explicitly documented lifecycle exception; own account and recent authentication |
| Representative, support, administrator or officer | No permission grants | Deferred roles/workflows fail closed, including mixed roles |

The typed permission vocabulary also names and explicitly denies real identity
verification, real government submission, real payment, unauthorized citizen-data
transfer, and unsupported representative/support/administrator/officer access.
Unknown permission strings are denied. `AuthorizationPolicy.evaluate()` returns a
stable machine-readable decision and safe explanation. `require()` maps absent or
stale required authentication to the existing 401 contract, other policy denials to
generic 403, and invokes the existing `SafetyPolicy.enforce()` for safety denials.

Synthetic application submission requires a server-built citizen context, an owner
ID from a validated server resource record, exact `SIMULATED_VERIFIED` state, simulated
provenance, Level 2, and `expires_at > now`; revoked, missing and expired evidence
fails. Sensitive simulation, deletion request and session-revocation permissions use
the existing inclusive five-minute `auth_time` helper. Neither fresh authentication
nor identity assurance overrides lifecycle, ownership, role or safety denials. Real
operations remain denied regardless of role or assurance.

The ownership helper accepts an internal owner identifier only after resource-owning
code loads and validates that resource. Never use a request-supplied owner ID as proof.
Resource mutations must repeat permission, ownership, lifecycle, expected-version and
assurance checks inside their transaction when state can change between evaluation
and write. The policy is necessary but does not implement consent, eligibility,
application-version approval, transaction confirmation, or business workflows.
No production routes, role assignment, representative access, administrator
management, simulated verification workflow, session revocation or deletion workflow
are implemented here. Emulator-backed race verification remains for Step 11.8.
