# GovSavi cross-feature API integration

This document records the backend contracts used by the Service Catalogue,
Life Navigator, GovAI, and Journey Preview. Catalogue records remain the source
of truth for stable service IDs and service details. Life Navigator responses
resolve recommendations against published catalogue records. GovAI can include
an optional service ID only when every validated citation refers to the same
catalogue service and that service is currently published.

All errors use the shared envelope:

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

## Endpoint matrix

All catalogue and Life Navigator discovery routes allow guests through the
`PUBLIC_SERVICE_DISCOVERY` permission. GovAI accepts guests and optionally
validates a supplied bearer token; it never loads citizen account context.
Journey Preview allows guests. An invalid bearer token is not downgraded to a
guest request.

| Method and path | Request fields | Response fields | Language behavior | Mobile consumer and error behavior |
|---|---|---|---|---|
| `GET /api/v1/services` | Query: `category`, `department_id`, `lang`, `limit`, `offset` | `items` with canonical `service_id`, department, category, localized title/description/processing time, demo and provenance fields; `total`, paging fields, `selected_language`, aggregate `fallback_applied` | `lang` defaults to `en`; unsupported codes resolve to English and set fallback state | `CatalogRepository` / services screen. Validation errors use shared 422 envelope; dependency failures use safe 500/503 envelope. |
| `GET /api/v1/services/search` | Query: required `q`, optional `category`, `department_id`, `lang`, `limit`, `offset` | `query`, service summary `items`, `total`, paging fields, `selected_language` | Same as service listing | `CatalogRepository` / services screen. Empty results are a successful empty list; invalid parameters use shared 422. |
| `GET /api/v1/services/{service_id}` | Path: canonical service ID; query `lang` | Full service detail: eligibility, documents, ordered application steps, fees, processing time, application methods, provenance and fallback metadata | Same as service listing | `CatalogRepository` / service detail screen, then Journey Planner. Unknown/unpublished service is 404 `RESOURCE_NOT_FOUND`. |
| `GET /api/v1/departments` | Query: `lang`, `limit`, `offset` | Department items with IDs, localized contact/description fields, provenance, paging, selected language | `lang` defaults to `en`; unsupported codes resolve to English and are marked as fallback | `CatalogRepository` / department screen. Invalid parameters use shared 422. |
| `GET /api/v1/departments/{department_id}` | Path: department ID; query `lang` | Department identity, localized detail, contacts, provenance and fallback metadata | Same as department listing | `CatalogRepository` / department detail screen. Unknown/inactive department is 404. |
| `GET /api/v1/life-navigator/events` | Query: `lang` | `items` with event ID/category/title/description, published `recommended_service_ids`; `total`, selected language and fallback state | Strict `en`, `si`, `ta`; default `en`; unsupported codes return shared 422 | `LifeNavigatorRepository` / Life Navigator. Catalogue unavailability returns safe 503. |
| `GET /api/v1/life-navigator/events/{event_id}` | Path: event ID; query `lang` | One localized event and only currently published recommendation IDs | Strict `en`, `si`, `ta`; default `en` | `LifeNavigatorRepository` / event guidance. Unknown event returns safe 404. |
| `POST /api/v1/life-navigator/detect` | JSON: `query`, optional `lang` (defaults `en`) | `query`, matched `items`, catalogue-backed `recommended_services` (ID, localized catalogue title/description, department ID, verification/demo state, document IDs and step count), selected language, aggregate fallback, localized disclaimer | Strict `en`, `si`, `ta`; detection uses keywords for the requested language | `LifeNavigatorRepository` / Life Navigator. No match is a successful empty result; invalid request is 422; catalogue outage is safe 503. |
| `POST /api/v1/assistant/answers` | JSON: `question`, `preferred_language`, optional `service_id` | `answer`, `language`, status, citations, limitations, demonstration flag, optional `suggested_service_id` | Strict `en`, `si`, `ta`; no implicit language fallback | `AssistantRepository` / GovAI screen. Sensitive input and insufficient evidence return bounded answer statuses; validation/auth errors use the shared envelope. Responses set `Cache-Control: no-store`. |
| `POST /api/v1/journeys/preview` | JSON: `service_id`, optional `language` (defaults `en`); additional fields rejected | Non-persistent preview, canonical service ID, ordered steps, documents, provenance, verification/demo state, missing-information codes, aggregate fallback and localized disclaimer | Strict `en`, `si`, `ta`; default `en` | `JourneyRepository` / Journey Planner. Unknown/unpublished IDs return safe 404; invalid requests 422; catalogue outage 503. |

The API route registration can be checked from the generated OpenAPI paths. The
mobile feature flags remain disabled by default; this contract does not claim a
live mobile runtime or production Firebase, Firestore, or Gemini integration.

## Service ID flow

| Canonical ID | Catalogue status in the local fixture | Life Navigator event | GovAI association | Journey Preview |
|---|---|---|---|---|
| `srv_birth_certificate_copy` | Published, demo data, `verified_official` source metadata; 4 steps, 0 required documents | `new_birth`; returned only while the catalogue record is published | Optional only when cited knowledge records all reference this ID | Resolves; empty documents are valid and reported as missing information |
| `srv_passport_ordinary` | Published, demo data, `verified_official` source metadata; 4 steps, 3 required documents | `international_travel`; returned only while published | Optional only when cited knowledge records all reference this ID | Resolves; language fallback is aggregate over fields in the preview |
| `srv_nic_application` | Published, demo data, `unverified` source metadata; 4 steps, 0 required documents | `international_travel`; returned only while published | Optional only when cited knowledge records all reference this ID | Resolves; verification and demo flags remain separate |
| `srv_senior_pension` | Published, demo data, `unverified` source metadata; 4 steps, 0 required documents | `retirement`; returned only while published | Optional only when cited knowledge records all reference this ID | Resolves; no eligibility is inferred by Life Navigator |

These fixture records are demonstration inputs. `verified_official` describes
source metadata and does not make a demo record an official GovSavi service or
an individual eligibility decision. No application is submitted or persisted.

## GovAI service-link rule

`suggested_service_id` is server-derived, never generated by the language
model. The server resolves each citation back to its current knowledge record,
requires every cited record to carry the same non-null catalogue service ID,
and checks that the catalogue record is published. It omits the field when the
mapping is missing, ambiguous, unavailable, or unpublished. Titles, departments,
fees, and service definitions continue to come from the Service Catalogue.

The current synthetic knowledge fixture has no catalogue association, so its
GovAI response has no suggested service ID. The backend does not manufacture a
passport recommendation to make a demo flow appear complete.
