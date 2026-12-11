# Dynamic Forms and Application Drafts

These endpoints provide stable schemas for Flutter rendering and save/resume.
The included templates are synthetic demonstrations for birth certificate,
passport, and pension journeys. They are not official forms and do not claim to
represent eligibility, required government declarations, or current department
procedures.

## Dynamic forms

- `GET /api/v1/forms/templates?service_id=...` lists bounded synthetic templates.
- `GET /api/v1/forms/templates/{template_id}/{version}` returns one immutable
  template version.
- `POST /api/v1/forms/templates/{template_id}/{version}/validate` validates
  submitted scalar values and returns normalized values plus field IDs and
  machine-readable errors. It does not store or log the submitted values and
  uses `Cache-Control: no-store`.

Templates expose ordered sections, localized Sinhala/Tamil/English labels and
help text, field type, required state, length/range constraints, select options,
and optional `visible_when` rules. Supported types are `text`, `textarea`,
`integer`, `decimal`, `date`, `boolean`, and `select`. Template versions are
immutable; clients must retain the version with a draft. Every template and
option is marked synthetic and includes a localized demonstration disclaimer.

Validation errors identify a field and one of `required`, `unknown_field`,
`invalid_type`, `invalid_value`, `out_of_range`, or `hidden_field`. Error
responses never echo submitted values. Input is bounded to 100 fields, 64
characters per field ID, and 5,000 characters per string before the more
specific template constraints are applied.

## Citizen application drafts

All `/api/v1/applications/drafts` routes require a verified Firebase identity
bound to an active citizen account. The server derives the citizen owner from
that binding. Draft reads and writes are private and use `Cache-Control:
no-store`.

- `POST /api/v1/applications/drafts` creates a draft using `template_id`,
  `template_version`, `language`, and an optional `answers` object.
- `GET /api/v1/applications/drafts` lists at most 100 drafts owned by the
  caller; `GET /api/v1/applications/drafts/{draft_id}` retrieves one draft for
  save/resume.
- `PATCH /api/v1/applications/drafts/{draft_id}` replaces the answers and may
  transition `draft` to `in_progress`. It requires `expected_version`; each
  successful update increments the version. A stale version returns `409
  RESOURCE_CONFLICT`.
- `DELETE /api/v1/applications/drafts/{draft_id}` requires `expected_version`
  and can delete only a draft whose status is still `draft`.

Draft activity contains only event ID, action type, version, and timestamp. It
never records form values. Cross-account reads are returned as not found. Draft
updates and deletion use Firestore transactions in production; local tests and
development use the in-memory repository unless `DRAFT_STORAGE_BACKEND=firestore`
is set. No endpoint submits an application to a government department.

## Document assistance and application review

These routes also require a verified Firebase identity bound to an active
citizen. They use the application draft's owner and current version.

- `GET /api/v1/applications/drafts/{draft_id}/documents` returns the service
  catalogue's required-document checklist, source metadata, localized quality
  guidance, and required documents that are still marked missing.
- `POST .../documents/{document_id}/synthetic-sample` creates a synthetic
  reference and demonstration-only extraction example. It accepts only the
  current `expected_version`; it never receives a file or image and does not
  mark the document as present.
- `PATCH .../documents/{document_id}` records a citizen checklist status of
  `missing`, `prepared`, or `checked` using `expected_version`.
- `PATCH .../documents/{document_id}/corrections` accepts corrections only for
  the synthetic `sample_code` and `sample_date` fields on the matching synthetic
  reference. It does not accept or process real document content.
- `GET /api/v1/applications/drafts/{draft_id}/review` reports missing required
  form fields, invalid fields, missing mandatory document IDs, draft version,
  and the current catalogue record version. It does not echo form values.
- `POST .../review/confirm` requires `expected_version` and
  `citizen_confirmed: true`. It requires recent authentication and valid
  synthetic identity assurance. The confirmation records both the new draft
  version and catalogue record version. Any later answer or document change
  increments the draft version and clears confirmation; a catalogue version
  change also makes the confirmation invalid on the next review.

All document and review responses use `Cache-Control: no-store`. The sample
extraction values are labeled synthetic and have no relation to an actual
citizen or document. Review confirmation is a demonstration acknowledgement;
it does not authorize or perform a government submission.

## Demonstration wallet

- `GET /api/v1/wallet?lang=en|si|ta` returns the caller's synthetic assurance
  summary, up to 100 demonstration receipts, and up to 100 synthetic document
  references. It includes no extraction fields or identity numbers.
- `DELETE /api/v1/wallet/documents/{draft_id}/{document_id}/{reference_id}?expected_version={n}`
  removes only the matching synthetic reference from the caller's draft. The
  operation is version checked and marks that checklist item missing.

New synthetic sample references show a 30-day demonstration reference expiry;
this is an application demo retention value, not a government document's
validity. The wallet includes the simulated assurance expiry from the existing
identity assurance model. Both are explicitly labeled synthetic. All wallet
responses use `Cache-Control: no-store`; receipt records cannot be removed via
this wallet route.

## Simulated submission and tracking

These routes require a verified Firebase identity bound to an active citizen,
recent authentication, and current Level 2 synthetic identity assurance. The
server checks ownership, complete form and document review, the expected draft
version, and a confirmation that matches that version before accepting a
submission request.

- `POST /api/v1/applications/drafts/{draft_id}/simulated-submission` accepts
  `expected_version` and a caller-generated `idempotency_key` (16–128 bounded
  ASCII characters). The same key returns the same receipt; a different key
  for an already submitted draft conflicts. The write transaction marks the
  draft `submitted_simulated` and creates one receipt atomically.
- `GET /api/v1/applications/submissions` lists up to 100 caller-owned receipts.
- `GET /api/v1/applications/submissions/{draft_id}` retrieves one caller-owned
  receipt.
- `POST /api/v1/applications/submissions/{draft_id}/cancel` accepts the
  submitted draft's version and can cancel only a receipt still in
  `demo_received` state.

Receipts carry the fixed label `DEMONSTRATION RECEIPT — NOT AN OFFICIAL
SUBMISSION`, `is_simulated: true`, and `real_submission_succeeded: false`.
Responses exclude the account owner ID and idempotency-key hash. Tracking
statuses are explicitly `demo_*`; they are not provided by government
departments. The prototype performs no external submission or payment. Once a
draft is submitted, answers and checklist state are immutable.

The request body for the submission route is:

```json
{
  "expected_version": 4,
  "idempotency_key": "client-generated-random-key"
}
```

The response contains a `receipt` with `receipt_id`, `draft_id`, `service_id`,
`template_id`, `template_version`, `language`, `submitted_draft_version`,
`status`, `activity`, and timestamps, plus a localized demonstration
`disclaimer`. Application and receipt routes use `Cache-Control: no-store`.

## Flutter integration

Render sections by `order`, fields in each section's `field_ids` order, and
evaluate `visible_when` using the current local answers. Keep
`template_id`/`template_version` with each saved draft; send the complete
current answer map on each versioned update. Show server field errors beside
matching controls and preserve drafts locally only under the app's approved
secure-storage policy. The applications Activity screen remains a placeholder;
these contracts are ready for that UI integration. Document screens should show
the source and synthetic disclaimer and must not expose a file picker for these
prototype APIs. Review confirmation should be offered only when the server says
the draft is complete and should follow the backend's recent-authentication and
synthetic-assurance requirements.

## Offline draft synchronization

`POST /api/v1/applications/drafts/{draft_id}/sync` requires the same active citizen authentication as draft updates. It accepts the complete current answer map and `expected_version`, and returns `{ "status": "synced", "draft_id": "…", "version": 3, "updated_at": "…" }`. A stale version returns `409 RESOURCE_CONFLICT`; the client must fetch the server draft and ask the citizen to resolve changes before retrying. Sync uses the same form field limits and is safe to retry only after reconciling the acknowledged version. It never queues or replays simulated submissions or other irreversible actions. Public catalogue responses advertise a five-minute cache window (search: one minute); Flutter should honor `Cache-Control` and keep cached data visibly stale when offline.

## Notifications

- `GET /api/v1/notifications?limit=20&unread_only=false` lists up to 100 caller-owned notifications, localized with `lang=en|si|ta`.
- `POST /api/v1/notifications/{notification_id}/read` marks one caller-owned notification read; repeating it is idempotent.
- `GET` and `PATCH /api/v1/notifications/preferences` read or version-update in-app/application lifecycle notification preferences.

Lifecycle messages are generic and omit form values, document details, and identity attributes. Duplicate event delivery is deduplicated by an opaque event key. All notification routes require Firebase authentication and active citizen ownership and use `Cache-Control: no-store`.

## OpenAPI and representative journeys

The checked-in `openapi-v1.json` is generated from the running FastAPI app and is the current versioned contract for Flutter. The birth certificate, passport, and pension forms are explicitly synthetic. Flutter should map service IDs from the catalogue into journey preview, save the returned journey ID, create a draft with the corresponding template ID/version, then follow the checklist, review, simulated submission, receipt/tracking, and notification APIs. These submissions remain demonstrations; templates do not assert official procedures.
