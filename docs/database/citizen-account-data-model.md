# Proposed Citizen Account Data Model

Step 11.1 design only. No collections, rules, indexes or live services are created.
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
