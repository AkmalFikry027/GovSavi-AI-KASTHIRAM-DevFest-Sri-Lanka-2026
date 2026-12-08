# Government Service Catalogue (Architecture & Specification)

> **Notice:** All demonstration records and examples described herein are marked **DEMO ONLY — NOT AN OFFICIAL GOVERNMENT SERVICE**. GovSavi is an independent prototype and does not claim official government partnership, endorsement, or live system integration.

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
| `GovernmentService` | Public government service specification | `service_id`, `department_id`, `category`, `title`, `description`, `eligibility`, `required_documents`, `fee_structure`, `processing_time`, `application_methods`, `official_url`, `search_keywords`, `is_published`, `is_demo`, `source_metadata` |
| `MultilingualText` | Tri-lingual container | `en` (canonical), `si` (Sinhala Unicode), `ta` (Tamil Unicode); provides `.localize(lang)` |
| `SourceMetadata` | Source provenance & disclaimer | `source_name`, `source_url`, `last_reviewed_date`, `verification_status`, `effective_date`, `disclaimer` |
| `DocumentRequirement`| Required citizen document | `document_id`, `name`, `description`, `is_mandatory`, `sample_available`, `notes` |
| `EligibilityCriterion`| Citizen qualification rule | `criterion_id`, `description`, `applies_to` |
| `FeeStructure` | Fee schedule and payment methods | `is_free`, `fees` (`list[FeeItem]`), `payment_methods` (`online`, `bank_deposit`, `cash`) |

### 2.2 Verification Statuses
- `verified_official`: Sourced and cross-checked against official department portal or government gazette.
- `synthetic_demo`: Explicitly generated demonstration record for testing and prototyping.
- `unverified`: Preliminary record pending administrative review.

---

## 3. Storage & Firestore Schema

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
**Response Structure:**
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
      "selected_language": "en",
      "fallback_applied": false
    }
  ],
  "total": 4,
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
**Response Structure (Illustrative Demo Record):**
```json
{
  "service_id": "srv_passport_ordinary",
  "department_id": "dept_immigration",
  "department": {
    "department_id": "dept_immigration",
    "code": "DIE",
    "name": "Department of Immigration and Emigration",
    "description": "Responsible for issuing Sri Lankan passports...",
    "contact_email": "controller@immigration.gov.lk",
    "contact_phone": "+94-11-5329000",
    "official_website": "https://www.immigration.gov.lk",
    "office_address": "'Suhurupaya', Subhuthipura Road, Battaramulla, Sri Lanka",
    "source_name": "Department of Immigration and Emigration Official Portal",
    "source_url": "https://www.immigration.gov.lk",
    "selected_language": "en",
    "fallback_applied": false
  },
  "category": "identity_and_travel",
  "title": "Application for an All-Countries Sri Lankan Passport",
  "description": "Issuance of a standard machine-readable/e-passport...",
  "eligibility": [
    {
      "criterion_id": "crit_sl_citizen",
      "description": "Applicant must be a recognized citizen of Sri Lanka by birth or registration.",
      "applies_to": null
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
    }
  ],
  "fee_structure": {
    "is_free": false,
    "fees": [
      {
        "fee_type": "Normal Service Processing Fee",
        "amount_lkr": 10000.0,
        "currency": "LKR",
        "notes": null
      }
    ],
    "payment_methods": ["cash", "bank_deposit", "online"]
  },
  "processing_time": "30 working days for Normal Service; 1 working day for Urgent One-Day Service.",
  "application_methods": ["in_person", "online"],
  "official_url": "https://www.immigration.gov.lk/pages_e.php?id=14",
  "is_published": true,
  "is_demo": true,
  "source_metadata": {
    "source_name": "Department of Immigration and Emigration Official Portal",
    "source_url": "https://www.immigration.gov.lk",
    "last_reviewed_date": "2026-01-15",
    "verification_status": "synthetic_demo",
    "effective_date": "2024-01-01",
    "disclaimer": "DEMO ONLY — NOT AN OFFICIAL GOVERNMENT SERVICE. For demonstration and prototyping purposes only."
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
