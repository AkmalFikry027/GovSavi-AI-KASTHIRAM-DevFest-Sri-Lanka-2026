# ADR 0002: Separate Account Authentication and Identity Assurance

Status: Accepted for the competition prototype — owner decisions recorded in Step 11.2.
Production and deferred integration decisions remain pending.

## Context

Firebase login establishes account control, not legal identity, citizenship,
service eligibility, consent or transaction approval. The prototype must use
synthetic data and cannot perform real verification or government transactions.
Existing module and safety boundaries must be preserved.

## Decision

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
Firebase email/password and Firebase password recovery are approved; retention,
assisted recovery and future authoritative providers remain pending. Step 11.2
implements model validation, Step 11.3 verifies Firebase tokens, Step 11.4 adds the
account repository/service foundation, and Step 11.5 adds reusable authorization
policy. Production routes, complete login flows, identity workflows, lifecycle
transitions and privileged-role provisioning remain future work. No production-
readiness claim is made.

Details and approval gates: [architecture](../architecture/authentication-and-identity.md),
[threat model](../security/authentication-threat-model.md),
[data model](../database/citizen-account-data-model.md), and
[implementation plan](../development/authentication-implementation-plan.md).


## Approved prototype parameters (Step 11.2)

- Firebase email/password authentication and Firebase password recovery; guest access
  without registration. No custom password store or token signer.
- Server-generated random UUIDv4 `citizen_id`, separate opaque Firebase UID binding;
  no account matching by email, phone or name. Citizen is the default role;
  privileged assignment is server-controlled and its workflow remains deferred.
- Synthetic verification only, valid for 24 hours from the explicitly supplied UTC
  issue timestamp. Sensitive-action reauthentication freshness is 5 minutes from
  verified `auth_time`; these models do not implement that authentication check.
- Sinhala, Tamil and English, Unicode display names and the existing presentation
  preferences (larger text, high contrast, voice guidance, screen-reader hints).
- Request-based deletion lifecycle; no retention duration is selected here.
- No real NIC, passport or biometric collection; representative access and
  authoritative government verification remain deferred and denied in the prototype.

Pending decisions include retention/backup/hold/anonymization policies for other data,
UID tombstones and account recreation, linking and assisted recovery, default language
and detailed accessibility UX, production event-retention durations, privileged provisioning, abuse limits,
consent/delegation and all authoritative integration choices. No new infrastructure
or production requirement is selected by this ADR.

## Approved prototype retention (Step 11.6.2)

The owner separately approved 30-day retention for `verification_events` and
`verification_operations` in the GovSavi prototype only. Configuration must use
`DEMO_VERIFICATION_EVENT_RETENTION_DAYS=30` and
`DEMO_VERIFICATION_IDEMPOTENCY_RETENTION_DAYS=30`; missing or other values do not
enable persistence. This approval does not establish retention for other data or
production. Production retention remains pending.
