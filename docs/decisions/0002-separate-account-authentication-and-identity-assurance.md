# ADR 0002: Separate Account Authentication and Identity Assurance

Status: Proposed — Step 11.1, pending owner approval.

## Context

Firebase login establishes account control, not legal identity, citizenship,
service eligibility, consent or transaction approval. The prototype must use
synthetic data and cannot perform real verification or government transactions.
Existing module and safety boundaries must be preserved.

## Proposed decision

Retain Firebase Authentication and Cloud Firestore under ADR 0001. Resolve a
verified Firebase UID to a random internal citizen account ID. Keep account status,
permissions, preferences, identity evidence and verification workflows in their
existing owning modules. Authorize every backend operation independently of
Firestore Security Rules. Distinguish guest, authenticated, simulated-assurance
and future authoritative-assurance contexts without treating them as role ranks.
Simulated evidence never satisfies authoritative requirements. No custom password
store, token signer, direct mobile citizen-record access or unrestricted admin access.

## Consequences

Account registration does not require identity artifacts. Authorization must join
current account state and ownership with validated evidence and applicable consent;
login alone is insufficient. Transactions protect local consistency; Firebase side
effects require idempotent reconciliation. More state and failure paths need tests.
Sign-in methods, retention, recovery and future authoritative providers remain owner
decisions. No functional service is implemented or production readiness claimed.

Details and approval gates: [architecture](../architecture/authentication-and-identity.md),
[threat model](../security/authentication-threat-model.md),
[data model](../database/citizen-account-data-model.md), and
[implementation plan](../development/authentication-implementation-plan.md).
