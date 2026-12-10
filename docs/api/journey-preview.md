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
