# Journey Preview API

## `POST /api/v1/journeys/preview`

Returns an ordered, catalogue-backed preview for a published government service.
This operation is read-only and does not create a citizen journey or submit an
application. It uses the existing public-service discovery permission and is
available to guests.

### Request

```json
{
  "service_id": "srv_passport_ordinary",
  "language": "en"
}
```

- `service_id` is required, 1–100 characters, and must match
  `^[a-z0-9_-]+$`.
- `language` is one of `en`, `si`, or `ta`; when omitted it defaults to `en`.
- Additional fields are rejected. The request accepts no citizen identifier,
  role, or personal information.

### Response

The response contains a stable preview reference (not a persisted record),
localized service information, ordered steps, required document references,
selected language and fallback state, provenance and verification status, demo
status, a localized disclaimer, and `missing_information`.

The catalogue does not associate documents with individual application steps;
documents are therefore returned at journey level. The service preserves the
catalogue's validated step order and does not infer steps, fees, documents, or
processing times.

`missing_information` may contain:

- `application_steps`: the catalogue has no application steps.
- `required_documents`: the catalogue has no required-document entries.
- `source_references`: neither a source URL nor source references are available.

When a record is marked as a demo or synthetic, the localized disclaimer
explicitly identifies synthetic catalogue data and states that no government
application is created or submitted.

### Errors

- `404 RESOURCE_NOT_FOUND`: service is unknown or unpublished.
- `422`: request fields, language, or service ID are invalid.
- `503 SERVICE_UNAVAILABLE`: the catalogue is unavailable.

Errors use the shared API error envelope; internal repository details are not
returned.

## Saved citizen journeys

Saved journeys use the same request fields as the preview and snapshot the
catalogue-backed preview at creation time. These routes require a verified,
active citizen account. The server derives the owner from the authenticated
Firebase UID binding; callers cannot supply an owner ID. Responses use
`Cache-Control: no-store`.

- `POST /api/v1/journeys` creates a saved journey and returns version `1`.
- `GET /api/v1/journeys` lists at most 100 journeys belonging to the caller.
- `GET /api/v1/journeys/{journey_id}` retrieves one caller-owned journey.
- `PATCH /api/v1/journeys/{journey_id}/progress` updates completed step numbers
  and checked document IDs. The request must include the current
  `expected_version`; a successful update increments the version. Stale writes
  return `409 RESOURCE_CONFLICT`. Unknown steps/documents are rejected.

Journey progress contains checklist state only. It must not contain citizen
documents, identity values, or application submissions. Production always uses
Firestore; local development and tests use the in-memory adapter unless
`JOURNEY_STORAGE_BACKEND=firestore` is configured.
