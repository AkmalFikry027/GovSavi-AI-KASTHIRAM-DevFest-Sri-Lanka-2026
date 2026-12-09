# Journey Preview Mobile Integration Contract

## Status and scope

This document describes the current implementation of
`POST /api/v1/journeys/preview` as implemented by the Journey Planner backend.
It is a read-only catalogue projection. It does not create a saved citizen
journey or submit a government application.

The examples below were captured from the running local FastAPI application
using the current in-memory catalogue fixtures. Request IDs in error examples
are sample UUIDs; actual responses contain a request-specific ID when available.
This is an implementation contract, not evidence of production deployment or
production Firestore behavior.

## Endpoint

```http
POST /api/v1/journeys/preview
Content-Type: application/json
Accept: application/json
```

### Request schema

The request is a JSON object with no additional fields (`extra="forbid"`):

| Field | Type | Required | Constraints/default |
|---|---|---:|---|
| `service_id` | string | Yes | Strict string, 1–100 characters, pattern `^[a-z0-9_-]+$`. Must identify a published catalogue service. |
| `language` | string enum | No | `en`, `si`, or `ta`; defaults to `en`. Unsupported values are rejected, not silently replaced. |

Send only `service_id` and `language`. Do not send citizen IDs, roles, names,
NIC values, application data, or other client-supplied identity or personal
information.

Example:

```json
{
  "service_id": "srv_passport_ordinary",
  "language": "en"
}
```

## Successful response schema

The response is a JSON object. Pydantic tuple fields serialize as JSON arrays.

| Field | Type | Nullability / meaning |
|---|---|---|
| `preview_id` | string | Non-persistent reference composed from service ID, record version, and selected language. It is not a saved journey ID. |
| `persistent` | boolean literal `false` | Always false. |
| `service` | object | Catalogue service projection described below. |
| `steps` | array of step objects | Ordered by the catalogue's validated `step_number`; can be empty. |
| `required_documents` | array of document objects | Catalogue-level requirements; can be empty. |
| `selected_language` | `"en" \| "si" \| "ta"` | Language selected by the catalogue projection. |
| `fallback_applied` | boolean | Aggregate indication that at least one localized field projected into the Journey Preview response used English fallback. Excluded catalogue fields (eligibility, fees, processing time, department description/address) are not counted, and the flag does not identify which projected field(s) fell back. |
| `provenance` | object | Source and review metadata described below. |
| `is_demo` | boolean | Identifies demo/synthetic catalogue content. |
| `disclaimer` | string | Server-provided, language-specific preview/demo notice. |
| `missing_information` | array of enum strings | Zero or more of `application_steps`, `required_documents`, `source_references`. |

### `service`

| Field | Type | Nullability / meaning |
|---|---|---|
| `service_id` | string | Catalogue service ID. |
| `department_id` | string | Catalogue department ID. |
| `department_name` | string | Localized department name. |
| `title` | string | Localized service title. |
| `description` | string | Localized service description. |
| `record_version` | integer | Catalogue version; minimum 1. |
| `verification_status` | `"verified_official" \| "synthetic_demo" \| "unverified"` | Status of the catalogue source record. |
| `is_demo` | boolean | Whether the service content is demo/synthetic. |

`service.verification_status` and top-level `is_demo` describe different
properties. They can both indicate verified-source status and demo status at
the same time. For example, a prototype record may cite a reviewed official
source while its catalogue data remains synthetic and is not an approved
government service. Do not present `verified_official` as government approval
of GovSavi, the demo record, or a citizen's circumstances.

### `steps[]`

| Field | Type | Nullability / meaning |
|---|---|---|
| `step_number` | integer | Minimum 1; order assigned in the catalogue. |
| `title` | string | Localized step title; catalogue may fall back to English. |
| `description` | string | Localized step description; catalogue may fall back to English. |

The catalogue validates unique, increasing step numbers. Render steps in their
returned order (or sort numerically by `step_number` if required by the client).
An empty list is allowed and corresponds to `application_steps` in
`missing_information`.

### `required_documents[]`

| Field | Type | Nullability / meaning |
|---|---|---|
| `document_id` | string | Stable catalogue document identifier. |
| `name` | string | Localized document name. |
| `description` | string or `null` | Optional localized detail. |
| `is_mandatory` | boolean | Catalogue requirement flag. |
| `sample_available` | boolean | Whether the catalogue says a sample is available. |
| `notes` | string or `null` | Optional localized notes. |

The array may be empty. Do not infer requirements from steps, other services,
or previous mock data. When empty, show that the catalogue does not provide a
document list and direct users to confirm requirements with the responsible
department.

### `provenance`

| Field | Type | Nullability / meaning |
|---|---|---|
| `source_name` | string | Source label. |
| `source_url` | string or `null` | Primary source URL, when available. |
| `last_reviewed_date` | string | Date in `YYYY-MM-DD` form. |
| `review_due_date` | string or `null` | Date in `YYYY-MM-DD` form, when set. |
| `verification_status` | `"verified_official" \| "synthetic_demo" \| "unverified"` | Source record verification status. |
| `source_references` | array of source-reference objects | May be empty. |

Each `source_references[]` object has:

| Field | Type | Nullability / meaning |
|---|---|---|
| `title` | string | Reference title. |
| `url` | string | Reference URL. |
| `accessed_date` | string | Date in `YYYY-MM-DD` form. |

The `source_url` and `review_due_date` may be `null`; the references array can
also be empty. If neither a source URL nor a source reference exists, the
backend includes `source_references` in `missing_information`.

### Missing-information codes

| Code | Meaning |
|---|---|
| `application_steps` | The catalogue has no application steps. |
| `required_documents` | The catalogue has no required-document entries. |
| `source_references` | Neither a source URL nor source references are available. |

These are the only codes in the backend response schema. In particular, there
is no `translated_steps` missing-information code. `fallback_applied` is a
single aggregate boolean computed across only the localized fields included in
the Journey Preview projection (`service.title`, `service.description`,
`service.department_name`, `steps[]`, and `required_documents[]`); it does not
identify which individual projected field fell back.

## Successful response examples

These are actual JSON responses from the local application and current
catalogue fixtures.

### Passport: `srv_passport_ordinary`

```json
{
  "preview_id": "journey-preview:srv_passport_ordinary:v2:en",
  "persistent": false,
  "service": {
    "service_id": "srv_passport_ordinary",
    "department_id": "dept_immigration",
    "department_name": "Department of Immigration and Emigration",
    "title": "Application for an All-Countries Sri Lankan Passport",
    "description": "Issuance of a standard machine-readable/e-passport for Sri Lankan citizens travelling overseas for employment, study, or tourism.",
    "record_version": 2,
    "verification_status": "verified_official",
    "is_demo": true
  },
  "steps": [
    {
      "step_number": 1,
      "title": "Prepare the application",
      "description": "Complete the current passport application form and obtain the photo studio acknowledgement."
    },
    {
      "step_number": 2,
      "title": "Gather supporting documents",
      "description": "Bring the original birth certificate and NIC with photocopies, any current passport with a biodata-page copy, and supporting documents where applicable."
    },
    {
      "step_number": 3,
      "title": "Submit and pay",
      "description": "Submit the completed application at the Department head office, a listed regional office, or a Sri Lankan mission. Pay the applicable normal or urgent fee."
    },
    {
      "step_number": 4,
      "title": "Receive the passport",
      "description": "The Department lists 30 working days for normal service and same-day service for urgent applications. Confirm the current collection instructions when applying."
    }
  ],
  "required_documents": [
    {
      "document_id": "doc_nic",
      "name": "National Identity Card (Original and clear copy)",
      "description": "Department for Registration of Persons issued National Identity Card.",
      "is_mandatory": true,
      "sample_available": true,
      "notes": null
    },
    {
      "document_id": "doc_birth_cert",
      "name": "Original Birth Certificate",
      "description": "Certified copy issued within 3 months by the relevant Divisional Secretariat.",
      "is_mandatory": true,
      "sample_available": true,
      "notes": null
    },
    {
      "document_id": "doc_photo_receipt",
      "name": "Digital Studio Photograph Acknowledgement Receipt",
      "description": "Acquired from an authorized photo studio meeting ICAO biometric standards.",
      "is_mandatory": true,
      "sample_available": false,
      "notes": null
    }
  ],
  "selected_language": "en",
  "fallback_applied": false,
  "provenance": {
    "source_name": "Department of Immigration and Emigration — Issue of Passports",
    "source_url": "https://www.immigration.gov.lk/pages_e.php?id=8",
    "last_reviewed_date": "2026-12-08",
    "review_due_date": "2027-03-08",
    "verification_status": "verified_official",
    "source_references": [
      {
        "title": "Issue of Passports",
        "url": "https://www.immigration.gov.lk/pages_e.php?id=8",
        "accessed_date": "2026-12-08"
      }
    ]
  },
  "is_demo": true,
  "disclaimer": "DEMO ONLY: This uses synthetic catalogue data. Preview only; no government application is created or submitted.",
  "missing_information": []
}
```

The record is marked `verified_official` for its source and separately
`is_demo: true`, with a demo disclaimer. Its procedure steps are English-only
in the fixture. When requesting Sinhala or Tamil, the catalogue may return
English fallback for those fields and `fallback_applied: true`; this boolean
does not identify the affected fields.

### Birth certificate copy: `srv_birth_certificate_copy`

```json
{
  "preview_id": "journey-preview:srv_birth_certificate_copy:v2:en",
  "persistent": false,
  "service": {
    "service_id": "srv_birth_certificate_copy",
    "department_id": "dept_registrar_general",
    "department_name": "Registrar General's Department",
    "title": "Issuance of Certified Copy of Birth Certificate",
    "description": "Request a certified copy of an already registered birth certificate. Availability, application routes, fees, and delivery options depend on the record being available in the e-BMD system.",
    "record_version": 2,
    "verification_status": "verified_official",
    "is_demo": true
  },
  "steps": [
    {
      "step_number": 1,
      "title": "Check record availability",
      "description": "Check the e-BMD portal or the relevant Divisional Secretariat. If the record is not in e-BMD, apply through the Divisional Secretariat where it was originally registered."
    },
    {
      "step_number": 2,
      "title": "Complete the application",
      "description": "Submit accurate details in the online e-BMD application, or obtain and complete the current form from a Divisional Secretariat."
    },
    {
      "step_number": 3,
      "title": "Pay the applicable fee",
      "description": "The RGD lists LKR 120 per copy when certificate details are known, or LKR 250 when a record search of up to two years is required. Online applicants receive a payment link."
    },
    {
      "step_number": 4,
      "title": "Choose delivery or collection",
      "description": "For local online applications, request postal delivery or collection at the relevant Divisional Secretariat. The RGD states this online process takes five working days."
    }
  ],
  "required_documents": [],
  "selected_language": "en",
  "fallback_applied": false,
  "provenance": {
    "source_name": "Registrar General's Department — Certified Copies",
    "source_url": "https://www.rgd.gov.lk/web/index.php/en/services/civil-registration/birth/obtain-certified-copies-translations",
    "last_reviewed_date": "2026-12-08",
    "review_due_date": "2027-03-08",
    "verification_status": "verified_official",
    "source_references": [
      {
        "title": "Obtaining Certified and Translated Copies of Certificates",
        "url": "https://www.rgd.gov.lk/web/index.php/en/services/civil-registration/birth/obtain-certified-copies-translations",
        "accessed_date": "2026-12-08"
      },
      {
        "title": "Fees Under Births and Deaths Registration Act",
        "url": "https://www.rgd.gov.lk/web/index.php/en/services/civil-registration/birth/charges",
        "accessed_date": "2026-12-08"
      },
      {
        "title": "Request Certified Copies Online",
        "url": "https://www.rgd.gov.lk/web/index.php/en/e-services/e-bmd/request-certified-copies-of-birth-marriage-and-death-certificates-online",
        "accessed_date": "2026-12-08"
      }
    ]
  },
  "is_demo": true,
  "disclaimer": "DEMO ONLY: This uses synthetic catalogue data. Preview only; no government application is created or submitted.",
  "missing_information": [
    "required_documents"
  ]
}
```

The empty `required_documents` array is the actual catalogue result. The
backend reports `required_documents` in `missing_information`; clients must not
fill the list from another service, a mock, or assumptions.

## Errors

Errors use the shared envelope:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Safe public message.",
    "details": []
  },
  "request_id": "request-specific UUID"
}
```

`error.details` is an array of objects with `location: (string | integer)[]`
and `code: string`. Error details do not include submitted values. Validation
locations are sanitized; unsupported field components are represented as
`"field"`.

### Invalid request (422)

For an empty `service_id`, the current handler returns:

```json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "The request is invalid.",
    "details": [
      {
        "location": ["body", "field"],
        "code": "INVALID_VALUE"
      }
    ]
  },
  "request_id": "b32ad3c4-3e2f-4d27-87c2-454848e36eec"
}
```

### Unsupported language (422)

For `"language": "fr"`:

```json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "The request is invalid.",
    "details": [
      {
        "location": ["body", "field"],
        "code": "UNSUPPORTED_VALUE"
      }
    ]
  },
  "request_id": "98a0da21-5f9b-4aef-86bc-c12ddde5c887"
}
```

### Unknown or unpublished service (404)

Unknown and unpublished IDs share the same response:

```json
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "The requested resource was not found.",
    "details": []
  },
  "request_id": "83c5c9bc-d4ff-4e39-be0e-88409de93b85"
}
```

### Catalogue unavailable (503)

When catalogue access raises the handled `RuntimeError`:

```json
{
  "error": {
    "code": "SERVICE_UNAVAILABLE",
    "message": "The service is temporarily unavailable.",
    "details": []
  },
  "request_id": "3df0d3a8-54ab-4194-a7b8-255b0c7b7cb4"
}
```

## Language and fallback behavior

The request accepts only `en`, `si`, and `ta`; omitted language defaults to
English. Unsupported codes produce HTTP 422 with `INVALID_REQUEST` and an
`UNSUPPORTED_VALUE` detail. For supported languages, catalogue text is
localized field by field. Where a translation is missing in a field projected by
Journey Preview, the projection uses English and sets the aggregate
`fallback_applied` flag; excluded catalogue fields do not trigger it. The flag
does not say which fields fell back, nor does the response provide a separate
translated-steps indicator.

The server disclaimer is localized for all three supported languages. The
current passport and birth-certificate fixtures have English-only application
steps, so a non-English preview can contain English step text while localized
service fields are returned. The client should show a generic fallback notice
when `fallback_applied` is true and must not invent translations.

## Authentication, privacy, and persistence

- The route requires `Permission.PUBLIC_SERVICE_DISCOVERY`; the authorization
  policy permits guests. A normal guest request needs no bearer token.
- An invalid bearer token supplied by a caller can still fail optional
  authentication; omit the authorization header for a guest request.
- The request contains only a catalogue service ID and language. The schema
  forbids additional fields, including citizen-supplied IDs and roles.
- The endpoint reads a published catalogue service and returns its projection.
  It does not accept or return citizen-specific journey state.
- `persistent` is the literal `false`; `preview_id` is a deterministic
  reference, not a database record identifier.
- No application is created or submitted. The demo disclaimer says so
  explicitly.
- Validation and application errors use safe messages/details and do not echo
  request values or internal repository exception details.
- This contract and local tests do not establish production authentication,
  Firestore, deployment, or integration behavior.

## Flutter mapping guidance

1. POST JSON containing only `service_id` and `language` to
   `/api/v1/journeys/preview`; set `Content-Type: application/json`.
2. Map `preview_id` to a preview/reference property and `persistent` to a
   boolean. Do not treat the reference as a saved journey.
3. Map `steps[].step_number` to the mobile step order and preserve the returned
   sequence.
4. Parse each document's ID, localized name, nullable description/notes,
   mandatory flag, and sample availability. Support an empty list.
5. Map nested `provenance` fields and each source reference. Handle nullable
   `source_url` and `review_due_date`; do not assume there is always a primary
   URL.
6. Preserve both service/provenance verification status and `is_demo`. Model
   the `synthetic_demo` enum value explicitly. Do not interpret
   `verified_official` as meaning `is_demo` is false or the service is approved.
7. Display the server-provided disclaimer. It may be combined with a localized
   client-side explanation, but do not replace or contradict it.
8. Treat `fallback_applied` as aggregate. A generic localized notice is
   appropriate; field-specific fallback claims are not.
9. Map only the backend's three `missing_information` codes. An empty document
   array for `srv_birth_certificate_copy` is valid.
10. Parse the shared error envelope and handle status/code separately (404,
    422, 503). Validation `details[].location` is a list of strings/integers,
    not a single string. The current Flutter `ApiErrorDetail` parser expects a
    string for `location`, so it must be corrected or safely adapted before
    consuming validation errors; otherwise parsing can fail and mask the
    original 422 response.

## Known limitations

- There is no per-field fallback metadata.
- The catalogue does not associate required documents with individual steps;
  requirements are returned at journey level.
- Some published catalogue services legitimately lack steps, documents, or
  provenance references; check `missing_information` and preserve empty arrays.
- The current fixtures are demo catalogue records. `verified_official` records
  source verification metadata only and is not proof of an official GovSavi
  channel, personal eligibility, or a citizen-specific outcome.
- The Flutter implementation still uses mock data. A live repository/parser,
  tests against this contract, and Flutter runtime validation remain
  outstanding. Do not enable live mode until these are complete.
- This endpoint does not persist journeys, track completion, accept
  citizen-specific application state, process payments, verify identity, or
  submit government applications.

## Backend source references

- [Journey route](../../backend/app/api/v1/journeys.py)
- [Journey request schema](../../backend/app/modules/journeys/schemas.py)
- [Journey response models](../../backend/app/modules/journeys/models.py)
- [Journey projection service](../../backend/app/modules/journeys/service.py)
- [Shared error schema](../../backend/app/core/exceptions/schemas.py)
- [Catalogue fixtures](../../backend/app/modules/catalog/fixtures.py)
- [Journey API tests](../../backend/tests/unit/test_journey_preview_api.py)
- [Journey service tests](../../backend/tests/unit/test_journey_preview_service.py)
