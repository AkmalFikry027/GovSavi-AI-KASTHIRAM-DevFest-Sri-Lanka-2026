# Authentication and Identity Threat Model

Step 11.1 proposed controls, not implemented guarantees. Read the
[architecture](../architecture/authentication-and-identity.md),
[data model](../database/citizen-account-data-model.md), and
[implementation gates](../development/authentication-implementation-plan.md).

## Assets and trust boundaries

Protect Firebase sessions, UID bindings, profiles, account/assurance state, consent,
delegations, and audit integrity. Flutter, user input, networks, AI output and
provider callbacks are untrusted. HTTPS crosses the client/API boundary; verified
Firebase claims establish a subject but never authorization. The API/Firestore
boundary uses privileged Admin credentials and bypasses Security Rules. External
identity providers need separate authorization and response validation. Device
access, project IAM compromise, malicious operators and stolen valid tokens remain
credible threats even after verification.

## Threats, controls and residual risks

- **Forged/wrong-project/expired/revoked tokens:** SDK signature, issuer, audience,
  subject/time and revocation checks; reject Firebase-disabled users; isolate emulator
  credentials, deny on outages. Residual: certificate/status dependencies can impair
  availability; configuration/IAM mistakes remain dangerous.
- **Replay and session theft:** HTTPS, no token logging/URLs, SDK-managed client
  persistence, minimal local cache, recent reauthentication for high-risk actions,
  all-session revocation and generic security notifications. Residual: ID tokens are
  bearer credentials; a stolen valid token can replay until rejected. No claim of
  device binding, per-device revocation, or prevention on compromised devices.
- **Horizontal escalation/IDOR:** derive citizen ID from verified UID, use `/me`,
  enforce resource ownership in services and queries, return generic 404 for hidden
  foreign resources. Test two synthetic accounts. Residual: future routes/repositories
  can omit checks; every new entry point needs security review.
- **Vertical escalation/mass assignment:** strict request allowlists, server-owned
  permission assignments, deny unknown actions, no admin wildcard or public role
  assignment. Reject profile fields such as status, UID, role and assurance. Residual:
  privileged IAM operators can bypass application checks; least privilege and audit
  segregation require deployment review.
- **Identity spoofing or simulated-to-real promotion:** deterministic server-controlled
  state machine, typed provenance, policy/expiry checks, synthetic fixture allowlist,
  fixed simulation labels, no AI approvals. Late callbacks cannot undo revocation.
  Residual: real providers need legal authorization, trust, duplicate-identity atomicity
  and independent validation; none exists in this prototype.
- **Account enumeration and recovery abuse:** no arbitrary UID/email/phone lookup,
  generic 401/404 messages, sanitized errors, bounded requests, future abuse limits
  and recovery policy. Firebase method-specific enumeration protection must be reviewed
  for the approved Firebase email/password and Firebase password-recovery methods. Residual: timing, provider responses and operational
  side channels require testing; rate limiting is not currently implemented.
- **Unauthorized representatives/confused deputies:** future grants require named
  parties, resources, purpose, consent, finite expiry and immediate revocation checks;
  log actor and subject separately, no transitive delegation. Residual: coercion and
  shared-device misuse require accessible consent/recovery support. Prototype denies
  representation entirely.
- **Status races, duplicate bootstrap and event tampering:** transactions, expected
  versions, stable retry identifiers, status checks before writes, reconciliation for
  Firebase side effects; narrow audit permissions. Residual: distributed Firebase/
  Firestore effects are not one transaction, and Firestore alone is not tamper-evident
  against privileged operators. In-flight work/downloads cannot be recalled.
- **Privacy leakage:** no raw citizen evidence, no client Firestore reads, no unrestricted
  AI access, minimal profile fields, non-cacheable protected API responses, redacted
  logs and generic errors. Clear client account state on logout. Residual: screenshots,
  OS backups, device malware and retained backups need production device/retention policy.
- **Consent/approval bypass:** privacy-owned scoped/versioned notices and checks,
  recent authentication plus explicit action confirmation; never infer approval from
  login, AI, role or assurance. Residual: deceptive/coercive UI remains possible;
  test plain-language voice/screen-reader journeys in `si`, `ta`, `en`.
- **Resource exhaustion:** bounded input, bounded queries, proposed rate limits and
  retry caps, fail closed on provider errors. Residual: revocation checks add remote
  calls; quotas and operational capacity require approval and load testing later.

## Prototype and production boundaries

Implemented today: runtime settings, safety policy, error/correlation/logging and
lazy provider foundations, plus Step 11.2 typed account/profile/binding/assurance/event
models, Step 11.3 token verification and recent-auth checks, Step 11.4 repositories,
and Step 11.5 deny-by-default authorization policy and opt-in dependencies. Mocked
tests exercise these boundaries; no production protected citizen endpoint exists.
Remaining competition functionality includes Firebase account login, application and
identity workflows, account lifecycle transition tooling and deletion/session effects.
Simulated functionality: synthetic identity attempts and clearly labelled outcomes
with demo policy enforcement. No real NIC, passport, biometrics or document uploads.

Future production requires formally authorized authoritative identity integrations,
reviewed eligibility rules, accessible recovery/assisted verification, consent and
retention governance, scoped delegation, abuse controls, audit integrity, IAM and
incident response. Real government verification, submissions and payments remain
prohibited in all current configurations; owner approval alone does not override
code policy. No government approval or production readiness is claimed.

## Planned evidence and release gate

Security tests cover missing/malformed/wrong-project/expired/revoked/disabled
credentials, outage denial, stale authentication, status restrictions, two-account
ownership, role/custom-claim injection, assurance expiry, recent authentication,
safety-policy denials, concurrent bootstrap and context isolation. Remaining security
tests must address unauthorized status changes, concurrent lifecycle transitions,
revocation/completion races and disabled future delegation. Privacy tests
must cover field allowlists, synthetic-only fixtures, simulation metadata, no secrets
in logs/errors, consent boundaries, account cache clearing and retryable deletion.
Use mocks and explicitly configured emulators only; never live services. Existing
runtime tests validate foundations, not real database concurrency or workflows.
Unresolved assisted recovery, retention and provider configuration still block
dependent implementation. Email/password and Firebase password recovery, 24-hour
simulated validity and 5-minute reauthentication freshness are approved. Assurance
workflow, account lifecycle transitions and production endpoints remain future work.


## Step 11.3 evidence and residual risks

Mocked tests cover invalid/expired/revoked/disabled/deleted credentials, required claim
validation and wrong project, stale/future auth time, malformed/duplicate/oversized
headers, provider/certificate outages, unexpected 500 handling, optional-auth fail-closed
behavior, unchanged public health, privacy-safe errors/logs and concurrent principal/
correlation isolation. Environment mismatch and production emulator denial occur before
SDK verification. The actual installed SDK exception classes and function signature
were inspected locally; no real cryptographic/provider behavior is independently
verified by mocks. See [implemented boundary](../architecture/authentication-and-identity.md#step-113-implemented-authentication-boundary).

Bearer replay/device compromise remains possible until revocation or expiry; revocation
checks depend on Firebase availability and normal SDK behavior. Rate limits, client
recovery, account binding/status and authorization are still unimplemented. Recent
password authentication is not MFA or legal identity assurance. No auth UID, token or
SDK diagnostic is added to general logs; no persistent audit store exists in this step.
