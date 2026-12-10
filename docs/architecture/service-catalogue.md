# Government Service Catalogue (Architecture & Specification)

> **Notice:** GovSavi is an independent prototype and does not claim government partnership, endorsement, or live system integration. Catalogue records can cite official sources without making GovSavi an official government service. Check each record's verification status and confirm current requirements with the responsible department before applying.

---

## 1. Overview & Purpose

The **Government Service Catalogue** module (`backend/app/modules/catalog/`) provides a structured, authoritative, and tri-lingual repository of Sri Lankan public services. It acts as the core knowledge base enabling citizens and AI guidance systems to discover eligibility requirements, required documentation, fee structures, processing timelines, and application channels across government departments.

### Key Objectives
1. **Source Authenticity & Traceability:** Every service and department record contains provenance metadata tracking official gazettes, department portals, review dates, and verification status.
2. **Tri-lingual Inclusion:** Native Unicode support for Sinhala (`si`), Tamil (`ta`), and English (`en`), with deterministic fallback to English and transparent fallback reporting (`fallback_applied: true`).
3. **Information Integrity:** Strict prohibition against runtime AI fabrication of government eligibility rules, fees, or procedural requirements. If information is unverified or missing, it is explicitly reported as unverified.
4. **Clean Abstraction:** Domain entities, repository interfaces, Firestore persistence adapters, and service business logic are completely decoupled.

---

## 2. Domain & Data Models

The catalogue domain models reside in `backend/app/modules/catalog/models.py`.

### 2.1 Core Entities

| Model | Description | Key Attributes |
| :--- | :--- | :--- |
| `Department` | Government ministry or department | `department_id`, `code`, `name`, `description`, `contact_email`, `contact_phone`, `official_website`, `office_address`, `source_metadata` |
| `GovernmentService` | Public government service specification | `service_id`, `department_id`, `category`, `title`, `description`, `eligibility`, `required_documents`, ordered `application_steps`, `fee_structure`, `processing_time`, `application_methods`, `official_url`, `search_keywords`, `record_version`, `record_updated_date`, `source_metadata` |
| `MultilingualText` | Tri-lingual container | `en` (canonical), `si` (Sinhala Unicode), `ta` (Tamil Unicode); provides `.localize(lang)` |
| `SourceMetadata` | Source provenance & freshness | `source_name`, `source_url`, `source_references` (title, URL, access date), `last_reviewed_date`, `review_due_date`, `verification_status`, `effective_date`, `disclaimer` |
| `DocumentRequirement`| Required citizen document | `document_id`, `name`, `description`, `is_mandatory`, `sample_available`, `notes` |
| `EligibilityCriterion`| Citizen qualification rule | `criterion_id`, `description`, `applies_to` |
| `ApplicationStep` | One step in the application journey | Increasing, unique `step_number`, localized `title` and `description` |
| `FeeStructure` | Fee schedule and payment methods | `is_free`, `fees` (`list[FeeItem]`), `verification_status`, `payment_methods` (`online`, `bank_deposit`, `cash`) |

`record_version` starts at 1 and must be incremented manually whenever a stored record changes. `record_updated_date` is the date the record content was last updated; it is separate from the source access and review dates. `review_due_date` is an internal freshness target, not a government expiry date. The current 90-day target is applied to priority records, including unverified records that need follow-up; it does not guarantee that the department's information remains unchanged.

### 2.2 Verification Statuses
- `verified_official`: Sourced and cross-checked against official department portal or government gazette.
- `synthetic_demo`: Explicitly generated demonstration record for testing and prototyping.
- `unverified`: Preliminary record pending administrative review.

Verification is per record and does not imply official endorsement of GovSavi. Keep unsupported eligibility and document requirements empty rather than presenting assumptions as official facts. Fee status is reported separately: `verified`, `not_listed`, or `unverified`. An absent fee listing must not be interpreted as a free service.

---

## 3. Storage & Firestore Schema

The repository is selected with `CATALOG_STORAGE_BACKEND=memory|firestore`. The safe default is `memory`, appropriate for local development and tests. Production configuration rejects `memory`; set `CATALOG_STORAGE_BACKEND=firestore` and supply the existing Firebase/Google Cloud project configuration and credentials through the application's supported runtime environment. Do not put credentials in the mobile client or commit them to `.env.example`.

The Firestore client is acquired lazily through the app-scoped `FirestoreClientProvider`. Catalogue records use the domain model shape below; older documents without the newly-added optional metadata and application-step fields continue to load using model defaults. Seed or update Firestore documents through the existing deployment/admin process; the prototype does not automatically write fixture changes to Firestore.

Firestore failures are logged with the operation and exception type only. Raw SDK exception text is not logged or returned to API clients; clients receive generic database error messages.

### Firestore integration validation status: pending

The catalogue Firestore adapter has not yet been validated against a running Firestore emulator or a project database. Current automated checks cover backend selection and exception-message redaction with a fake provider; they do not prove Firestore query behavior, permissions, or stored-document compatibility. The existing Firebase emulator suite exercises account/authentication flows, not the catalogue adapter.

Before enabling Firestore for catalogue traffic, add and run emulator-backed tests for:
1. Seeding and reading service and department documents, including source references, review metadata, record versions, and ordered application steps.
2. Category/department filters, pagination, search, unpublished-record exclusion, and missing-document behavior.
3. Loading pre-existing catalogue documents that omit the new optional fields.
4. Firestore emulator connection configuration and failure handling without falling back to memory or live credentials.

Production Firestore connectivity, IAM permissions, and live data migration remain unverified. Do not deploy the catalogue with Firestore until these validations pass; production settings require the Firestore backend.

When connecting to Google Cloud Firestore, the catalogue records are stored in two top-level collections:

### Collections
1. `government_departments`: Keyed by `department_id` (e.g., `dept_immigration`, `dept_inland_revenue`).
2. `government_services`: Keyed by `service_id` (e.g., `srv_passport_ordinary`, `srv_tin_registration`).

### Search Strategy
Because Cloud Firestore does not provide native arbitrary multi-field full-text search, GovSavi implements a practical two-tier search strategy:
1. **Keyword Pre-tokenization:** Each service record maintains a pre-tokenized `search_keywords` array containing keywords and acronyms across Sinhala, Tamil, and English (e.g., `["passport", "balapathraya", "බලපත්‍රය", "கடவுச்சீட்டு"]`).
2. **Repository Token Matching:** The search protocol matches query tokens across titles, descriptions, and keywords. This design isolates search behind `CatalogRepository(Protocol)`, allowing clean drop-in replacement with Algolia, Elastic, or Google Cloud Vertex AI Search in future phases.

---

## 4. REST API Specification (`/api/v1`)

Public service discovery endpoints are protected by the `public.service_discovery` permission policy, allowing guest and authenticated citizen access.

### 4.1 List Services
```http
GET /api/v1/services?category={category}&department_id={dept_id}&lang={en|si|ta}&limit={1-50}&offset={n}
```
**Response Structure (excerpt; new metadata fields are additive):**
```json
{
  "items": [
    {
      "service_id": "srv_passport_ordinary",
      "department_id": "dept_immigration",
      "department_name": "Department of Immigration and Emigration",
      "category": "identity_and_travel",
      "title": "Application for an All-Countries Sri Lankan Passport",
      "description": "Issuance of a standard machine-readable/e-passport...",
      "processing_time": "30 working days for Normal Service; 1 working day for Urgent One-Day Service.",
      "is_free": false,
      "is_demo": true,
      "application_methods": ["in_person", "online"],
      "source_name": "Department of Immigration and Emigration Official Portal",
      "source_references": [
        {
          "title": "Issue of Passports",
          "url": "https://www.immigration.gov.lk/pages_e.php?id=8",
          "accessed_date": "2026-12-08"
        }
      ],
      "verification_status": "verified_official",
      "last_reviewed_date": "2026-12-08",
      "review_due_date": "2027-03-08",
      "record_version": 2,
      "record_updated_date": "2026-12-08",
      "selected_language": "en",
      "fallback_applied": false
    }
  ],
  "total": 5,
  "limit": 20,
  "offset": 0,
  "selected_language": "en",
  "fallback_applied": false
}
```

### 4.2 Search Services
*Registered ahead of `/{service_id}` to prevent path conflicts.*
```http
GET /api/v1/services/search?q={query}&category={category}&department_id={dept_id}&lang={en|si|ta}&limit={1-50}&offset={n}
```

### 4.3 Get Service Detail
```http
GET /api/v1/services/{service_id}?lang={en|si|ta}
```
**Response Structure (excerpt):**
```json
{
  "service_id": "srv_passport_ordinary",
  "department_id": "dept_immigration",
  "category": "identity_and_travel",
  "title": "Application for an All-Countries Sri Lankan Passport",
  "application_steps": [
    {
      "step_number": 1,
      "title": "Prepare the application",
      "description": "Complete the current passport application form and obtain the photo studio acknowledgement."
    }
  ],
  "fee_structure": {
    "is_free": false,
    "verification_status": "verified"
  },
  "official_url": "https://www.immigration.gov.lk/pages_e.php?id=8",
  "is_published": true,
  "is_demo": true,
  "record_version": 2,
  "record_updated_date": "2026-12-08",
  "source_metadata": {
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
    ],
    "disclaimer": "Prototype service guide based on the cited official source. GovSavi is not a government service; confirm current requirements with the Department."
  },
  "selected_language": "en",
  "fallback_applied": false
}
```

### 4.4 List Departments
```http
GET /api/v1/departments?lang={en|si|ta}&limit={1-50}&offset={n}
```

### 4.5 Get Department Detail
```http
GET /api/v1/departments/{department_id}?lang={en|si|ta}
```

---

## 5. Adding & Updating Verified Catalogue Records

To add or update records safely:
1. **Verify Official Sources:** Verify all procedural steps, required documents, and gazetted fees against official `.gov.lk` websites or gazette notices.
2. **Never Commit Real Citizen Data:** Under no circumstances should real citizen identities, personal application cases, or officer credentials be embedded in catalogue models.
3. **Maintain Tri-lingual Unicode:** Ensure Sinhala and Tamil translations preserve correct UTF-8 strings.
4. **Set Accurate Provenance:** Specify `source_name`, `source_url`, and `last_reviewed_date` (ISO format `YYYY-MM-DD`). Mark testing/development data with `is_demo: true` and `verification_status: "synthetic_demo"`.
5. **Cite every reviewed source:** Populate `source_references` with the exact official page or gazette URL, its title, and the date it was accessed. Do not treat a department home page as verification of specific requirements.
6. **Keep the journey ordered:** Add application steps with unique, ascending `step_number` values. Include only procedures confirmed by the cited sources; otherwise state that the user should confirm with the department.
7. **Track freshness and revisions:** Set `record_updated_date`, increment `record_version` on every content change, and set `review_due_date` as an internal review target. The current priority-record target is 90 days after review, not a government deadline.
8. **Separate unknown from free:** Use `not_listed` or `unverified` fee status when no authoritative fee was confirmed; do not mark the service free unless that is verified.

The API additions (`application_steps`, source references, verification and review metadata, fee status, record version, and update date) preserve existing response fields. No existing field was renamed or removed. Clients with strict response decoders should allow these additional properties. A future removal or type change to existing fields would be a breaking API change and must be announced and versioned separately.

### Priority record coverage

The prototype currently contains five published service records under five departments, plus one unpublished test fixture. Passport and birth-copy guides have cited official pages; the birth-copy record deliberately leaves eligibility and required documents empty because those details were not verified in the reviewed sources. TIN registration, NIC, and pension entries are marked `unverified` where complete procedural requirements could not be confirmed. NIC and pension steps are navigation prompts, not official process claims. Confirm these records with the relevant departments before presenting them as authoritative.
