# Flutter handoff: Step 11 APIs

This is a client integration guide for the implemented local prototype API. It does
not authorize production use. Configure an environment-specific API base URL; for the
local Compose backend use `http://127.0.0.1:8000/api/v1`. The deployed HTTPS URL must
come from the project owner. Keep Firebase client configuration in the Flutter app;
never ship Firebase Admin credentials or access Firestore citizen collections from
the client.

## Authentication and account setup

Sign in with the approved Firebase Authentication client flow. Send the current Firebase
ID token on every protected request as `Authorization: Bearer <id-token>`. Refresh via
the Firebase SDK when it reports an expired token, then retry once where safe. Do not
loop retries for 401/403/409/422 responses. A missing, invalid, expired, revoked or
disabled token receives 401; show a localized sign-in or reauthentication action without
displaying token details.

After sign-in, call `POST /accounts/me` to initialize the server account. The server
creates the internal citizen identifier, citizen role, profile and unverified assurance.
The client must not send a UID, citizen ID, role, lifecycle status or assurance. A
repeat call is idempotent and preserves the existing profile.

Example request:

```json
{
  "preferred_display_name": "Demo Citizen",
  "preferred_language": "ta",
  "accessibility_preferences": {"voice_guidance": true}
}
```

Successful initialization returns 201; repeat initialization returns 200. `GET
/accounts/me` retrieves the caller's account summary. An active account includes its
profile; a non-active account may include only a deletion receipt where applicable.
Sensitive responses are marked `Cache-Control: no-store`; avoid persisting them in
unencrypted local storage.

## Profile requests

Use `PATCH /accounts/me/profile` with the current positive `expected_version` and only
the fields being changed. Omitted fields remain unchanged. The display name may be
cleared with `null`; language and accessibility preferences may not. A nested
accessibility update is partial. A stale version returns 409: reload the profile,
explain that it changed, and let the citizen review before retrying. Do not silently
retry a stale edit.

```json
{
  "expected_version": 1,
  "preferred_language": "si",
  "accessibility_preferences": {"voice_guidance": true}
}
```

Profile strings support Sinhala, Tamil and English Unicode. Localize errors and retain
plain language, screen-reader names, generous control sizes and an equivalent accessible
path for voice guidance.

## Identity assurance and simulation

`GET /accounts/me/identity-assurance` returns the effective assurance projection. A
simulation is never authoritative identity verification and must be shown with the
server-provided simulation disclaimer. `POST
/accounts/me/identity-assurance/simulations` requires recent authentication (within the
approved five-minute window), active-account permission, demo mode and an allowed
development/testing environment. Present a reauthentication flow after the server
returns 401 for stale authentication.

```json
{
  "operation_id": "a528d9bb-4e6b-4f45-867e-847646f00e4d",
  "scenario_id": "demo_success_v1",
  "confirm_simulation": true
}
```

Generate a fresh UUIDv4 per intended operation and preserve it when retrying that same
operation after an uncertain network result. Only `demo_success_v1` and
`demo_rejection_v1` are accepted. Do not submit NIC/passport values, documents, images,
biometrics, client-selected outcomes or timestamps. A repeat operation returns its
historical result; `currently_effective` indicates whether simulated assurance remains
valid. Show success and rejection as simulated outcomes, never as government approval.

## Deletion request and session revocation

`POST /accounts/me/deletion-requests` requires `{"confirm_deletion": true}` and recent
authentication. It creates a request and immediately restricts ordinary account access;
it does not delete the Firebase user or physically erase records. Display the receipt
and avoid promising a completion date.

`POST /auth/sessions/revoke` requires `{"confirm_all_sessions": true}` and recent
authentication. A 204 means Firebase refresh-token revocation was confirmed. Clear
local Firebase session and cached account data after that response. If the request
returns 503, revocation is uncertain; explain safely and do not claim success. Subsequent
requests using revoked credentials should require a fresh sign-in.

## Errors, loading, offline and retry behavior

API errors use a stable `error.code`, safe message/details and request ID; the request
ID is also returned in `X-Request-ID`. Present localized, actionable text and do not
show stack traces or raw provider errors. Common statuses: 401 authentication or recent
authentication required; 403 permission/lifecycle/safety denial; 409 version, lifecycle
or operation conflict; 422 invalid request; 503 dependency unavailable. Preserve
request IDs for support diagnostics, without attaching citizen content.

Show an accessible loading state and keep the prior profile visible during refresh. For
offline reads, clearly label cached data as stale; do not submit profile mutations or
verification simulations until connected. Retry safe GET requests with bounded backoff.
For a timed-out simulation, retry only with the same operation UUID. Require explicit
citizen review before retrying profile conflicts or deletion actions. Provide equivalent
Sinhala (`si`), Tamil (`ta`) and English (`en`) strings, and do not rely on color alone.

## Local development

Run the backend from the repository root with `docker compose up --build` when Docker
Desktop is available, then use the base URL above. For host development, start the
FastAPI app from `backend/` with the project's documented environment. Firebase emulator
setup uses `scripts/test_firebase_emulators.sh` with the isolated demo project. The
expanded suite contains ten real Auth/Firestore cases, all of which passed locally
against the isolated demo project. Mock-based API tests remain useful for fast feedback.
No production base URL, cloud credential or live service is included here.

## Current verification status

As of 2026-12-07, the host suite reports 540 passed and ten emulator-only skips; the
explicit emulator run reports ten passed. Flutter source
and Flutter test files are still absent from `apps/mobile/`; this handoff documents the
backend contract and does not represent a tested mobile client.
