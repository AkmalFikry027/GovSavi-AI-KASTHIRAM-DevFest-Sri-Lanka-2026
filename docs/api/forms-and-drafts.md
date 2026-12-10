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

## Flutter integration

Render sections by `order`, fields in each section's `field_ids` order, and
evaluate `visible_when` using the current local answers. Keep
`template_id`/`template_version` with each saved draft; send the complete
current answer map on each versioned update. Show server field errors beside
matching controls and preserve drafts locally only under the app's approved
secure-storage policy. The applications Activity screen remains a placeholder;
these contracts are ready for that UI integration.
