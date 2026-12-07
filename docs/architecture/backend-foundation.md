# Backend Foundation Architecture

> **Implementation Status:** **FastAPI Foundation, Typed Settings, Safety Policy, API Error Handling, Structured Logging, and Lazy Cloud Client Providers Implemented; Domain Architecture Proposed.** The application factory, versioned router, `GET /api/v1/health` liveness endpoint, centralized runtime settings, prototype safety policy, API error contract, and lazy Firebase/Firestore/Gemini provider foundations exist. Step 11.2 adds typed account/profile/binding/assurance/event models and validation only. Step 11.3 adds Firebase ID token verification and opt-in authentication dependencies. Account services, database operations, authorization, and other external operations are **not yet implemented**; this document describes their intended boundaries.

## 1. Architectural Style and Technology Stack

The GovSavi backend is designed as a **modular monolith** built with **Python 3.12** and **FastAPI**, exposing **versioned REST APIs** (`/api/v1`) and deployed as a containerized service on **Google Cloud Run**.

Preserved platform components:

- **API Framework:** FastAPI (Python 3.12)
- **Database:** Cloud Firestore (primary application database)
- **Authentication:** Firebase Authentication
- **AI Provider:** Google Gemini (controlled backend interface)
- **Deployment & CI/CD:** Google Cloud Run & GitHub Actions

## 2. Backend Directory Structure

Under `backend/`, the foundation is organized into clear, non-overlapping layers:

```text
backend/
├── app/
│   ├── api/v1/                     # Versioned REST endpoints (thin HTTP/transport layer)
│   ├── core/
│   │   ├── config/                 # Typed environment & runtime configuration
│   │   │   ├── __init__.py         # Public Settings imports
│   │   │   └── settings.py         # Validation and cached settings loader
│   │   ├── exceptions/             # Typed API errors and centralized handlers
│   │   │   ├── codes.py            # Stable error and validation detail codes
│   │   │   ├── exceptions.py       # Typed application exceptions
│   │   │   ├── handlers.py         # Privacy-preserving FastAPI handlers
│   │   │   └── schemas.py          # Standard JSON error response schemas
│   │   ├── logging/                # Structured, PII-redacted logging setup
│   │   └── security/               # Token verification, RBAC/ownership helpers, crypto utilities
│   ├── db/                         # Firestore client lifecycle, transaction helpers, schema registries
│   ├── middleware/                 # Request ID, security headers, rate limiting, PII-safe request logging
│   ├── workers/                    # Asynchronous background jobs (retention cleanup, notification dispatch, reviews)
│   ├── integrations/               # Controlled adapters to external services
│   │   ├── firebase/               # Firebase Auth & Admin SDK initialization
│   │   ├── gemini/                 # Controlled Gemini reasoning & multimodal adapters
│   │   ├── government/demo/        # Simulated government service endpoints for prototype workflows
│   │   ├── identity_providers/     # Authoritative / clearly labelled simulated identity verification adapters
│   │   ├── speech/                 # Speech-to-text and text-to-speech adapters
│   │   └── storage/                # Controlled object storage adapter (for files/documents outside Firestore)
│   ├── modules/                    # Domain modules (strictly bounded)
│   └── shared/
│       ├── dependencies/           # Shared FastAPI dependencies
│       ├── schemas/                # Shared DTOs / API response envelopes
│       └── utils/                  # Stateless cross-cutting utilities
├── scripts/                        # Backend maintenance & future schema migration scripts
└── tests/
    ├── unit/                       # Pure module unit tests
    ├── integration/                # Emulator-backed integration tests
    ├── security/                   # AuthZ, IDOR, injection, fraud & AI boundary tests
    └── privacy/                    # Consent, minimization, DSAR, retention & deletion tests
```

## 3. Domain Module Responsibilities and Boundaries

All business capabilities live in `backend/app/modules/`. Modules own their domain rules and data access patterns and interact through explicit service interfaces rather than bypassing another module's storage ownership.

### Identity, Security, Privacy, and Governance Modules

| Module | Status | Core Responsibility | Explicit Boundary |
|---|---|---|---|
| `auth` | Existing scaffold | Firebase ID token verification, session validation, reauthentication checks for high-risk actions | Manages **authentication** only; does not store citizen legal identity or profile preferences |
| `users` | Existing scaffold | Application account records, UI language (`si`/`ta`/`en`), accessibility preferences, account status | Manages **application accounts** only; separate from legal citizen identity |
| `identity` | **New scaffold** | Verified citizen identity lifecycle, identity assurance levels, protected identity attributes, identity status, unique verified identity references | Manages **verified citizen identities**; does not handle login tokens (`auth`) or evidence assessment workflows (`verification`) |
| `verification` | Existing scaffold | Verification workflows, evidence collection/assessment, coordination with `integrations/identity_providers/` | Manages **verification workflows and evidence assessment**; does not store long-term verified identity state (`identity`) or fraud risk decisions (`fraud`) |
| `fraud` | **New scaffold** | Duplicate identity prevention coordination, fraud risk scoring, suspicious activity detection, application abuse prevention, manual review coordination | Manages **fraud-related risk decisions**; distinct from AI/content safety (`safety`) |
| `safety` | Existing scaffold | Application and AI safety controls, prompt-injection safeguards, output grounding checks, safe escalation | Manages **application and AI safety controls**; distinct from account/identity fraud detection (`fraud`) |
| `privacy` | **New scaffold** | Data processing purposes, consent management, data access requests, retention policies, eligible deletion requests, personal data sharing permissions | Manages **privacy policies and citizen data rights** |
| `delegation` | **New scaffold** | Trusted representatives, time-limited delegated permissions, permission revocation, authorized citizen assistance (e.g., family/community helpers) | Manages **delegated authorization**; requires explicit citizen consent and auditable scope limits |
| `notifications` | **New scaffold** | Secure application notifications, security alerts, notification preferences, privacy-preserving notification content | Manages **notification orchestration and content sanitization** (distinct from `apps/mobile/lib/features/notifications/` client presentation) |
| `audit` | Existing scaffold | Tamper-evident logging of authorized security, privacy, verification, delegation, and business events | Records **audit events**; must remain append-oriented and free of raw PII/secrets |

### Citizen Service and AI Assistance Modules

| Module | Status | Core Responsibility |
|---|---|---|
| `assistant` | Existing scaffold | Conversational orchestration using controlled Gemini interfaces and grounded knowledge |
| `voice` | Existing scaffold | Voice-first request/response orchestration coordinating speech integrations |
| `catalog` | Existing scaffold | Discovery and metadata for available government services and eligibility summaries |
| `journeys` | Existing scaffold | Multi-step life-event and service journey guidance |
| `forms` | Existing scaffold | Reusable multilingual form schemas, field definitions, and validation rules |
| `applications` | Existing scaffold | Citizen draft and active service application lifecycle |
| `documents` | Existing scaffold | Document checklist tracking and controlled metadata/storage coordination (no raw images in Firestore) |
| `knowledge` | Existing scaffold | Retrieval of reviewed, versioned, source-backed public service content (`data/knowledge/`) |
| `submission` | Existing scaffold | Controlled official/simulated service submission orchestration (gated by verification and user confirmation) |
| `feedback` | Existing scaffold | Citizen feedback and service quality reporting |

## 4. Integration Layer Boundaries

- `integrations/firebase/`: Lazy Firebase Admin app setup for future account authentication flows.
- `integrations/identity_providers/`: Authoritative (or prototype-simulated) citizen identity verification providers. Separate from `integrations/government/demo/`, which simulates downstream government service submission/status endpoints.
- `integrations/gemini/`: Lazy Google GenAI client provider; future AI operations must enforce data minimization, structured outputs, and safety filtering.
- `integrations/storage/`: Controlled object storage for uploaded documents outside Firestore.
- `integrations/speech/`: Speech-to-text and text-to-speech providers supporting Sinhala, Tamil, and English.

## 5. Supporting Cross-Cutting Infrastructure

- `infrastructure/firebase/`: Firestore security rules, indexes, and emulator configuration.
- `infrastructure/cloud-run/` & `infrastructure/docker/`: Container packaging and Cloud Run service configuration.
- `infrastructure/monitoring/`: Alerting, health metrics, and security/reliability observability configuration (free of PII).

## 6. Proposed Citizen Authentication and Identity Architecture

Step 11.1 is documentation only; authentication and domain services remain unimplemented.
See [authentication and identity](authentication-and-identity.md),
[authentication threat model](../security/authentication-threat-model.md),
[citizen account data model](../database/citizen-account-data-model.md),
[implementation sequence and proposed APIs](../development/authentication-implementation-plan.md),
and [proposed ADR 0002](../decisions/0002-separate-account-authentication-and-identity-assurance.md).
Step 11.2 model validation and Step 11.3 token verification are implemented. Account repositories, authorization and further service work wait for owner approval.
