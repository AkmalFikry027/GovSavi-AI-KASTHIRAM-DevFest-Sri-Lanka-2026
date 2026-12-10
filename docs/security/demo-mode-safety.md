# Demo Mode and Runtime Safety

## Purpose and Scope

The backend safety policy is implemented in
[`backend/app/core/security/safety_policy.py`](../../backend/app/core/security/safety_policy.py).
It provides a fail-closed decision point for prototype operations and uses the
validated [`Settings`](../../backend/app/core/config/settings.py) object. It
does not authenticate users, authorize access to citizen data, or connect to
external services.

An allowed decision means only that the operation category is permitted by this
prototype safety policy. It never grants a user identity, role, consent,
ownership, or permission.

## Operation Classification

| Classification | Operations | Policy |
|---|---|---|
| Public | Public government service discovery | Permitted by this policy |
| Prototype | AI assistance; application preparation | Permitted by this policy; separate input, privacy, and authorization controls are still required |
| Simulated | Synthetic document processing; simulated identity verification; simulated application submission | Permitted only when `DEMO_MODE=true` |
| Real-world | Real identity verification; real government submission; real government payment | Always denied |
| Unauthorized data transfer | Unauthorized citizen data transfer | Always denied |
| Unknown | Any unrecognized operation identifier | Denied by default |

Real identity verification, government submissions, payments, and unauthorized
citizen data transfer remain denied in every environment. Changing `APP_ENV`,
enabling demo mode, or providing AI-generated instructions cannot override
these restrictions. `DEMO_MODE` only enables explicitly classified simulated
operations; it does not grant authentication or authorization privileges.

## Evaluation and Enforcement

`SafetyPolicy.evaluate()` returns a structured decision with a permitted flag,
stable reason code, operation classification, and a safe explanation.
`SafetyPolicy.enforce()` returns an allowed decision or raises
`OperationDeniedError` for a denial. Unknown values fail closed and are not
echoed into the explanation.

FastAPI handlers can obtain the policy through `get_safety_policy()`, which
receives the validated settings via dependency injection. **Injecting the
dependency alone does not protect an endpoint.** Every future sensitive
handler must explicitly call `policy.enforce(operation)` before performing any
side effect, and must independently enforce authentication, authorization,
resource ownership, consent, and any required reauthentication. AI output and
other untrusted input must never select an override or bypass policy checks.

## Simulation Response Requirements

`SIMULATION_METADATA` is reusable response metadata that identifies a result as
simulated and fixes official approval, real submission success, and verified
citizen identity to false. Future simulated responses must preserve this
metadata and clearly label their result as simulated. They must not claim
official government approval, a successful real submission, or verified
citizen identity.

Only clearly labelled synthetic test data may be used. Do not log credentials,
document contents, identity numbers, or sensitive request payloads. The policy
does not log request data.

## Production and Current Limitations

Configuration validation rejects demo mode in production, and the policy
continues to deny all real-world operations regardless of environment. A
production configuration or a future integration cannot enable a prohibited
operation by setting an environment variable; any policy change requires an
explicit reviewed code change.

This is a policy foundation only. Authentication, authorization, consent,
identity verification, government submission, payment, document processing,
AI integrations, endpoint exception handling, and response serialization are
not implemented here. The FastAPI dependency does not install middleware or
automatically enforce policy on routes. No external service was called to
evaluate a policy decision.
