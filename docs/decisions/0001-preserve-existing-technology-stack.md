# ADR 0001: Preserve Existing Technology Stack

- **Status:** Accepted
- **Date:** 2026-12-06
- **Scope:** Entire GovSavi platform (`apps/mobile/`, `backend/`, `infrastructure/`, `docs/`)

## Context

GovSavi is an active collaborative team project with an established repository scaffold (`scripts/validate_scaffold.sh`), CI pipeline (`.github/workflows/ci.yml`), and technology choices documented in `README.md`. As the backend foundation is strengthened for citizen identity integrity, privacy, security, and responsible AI, consistency across contributors and coding agents is critical to avoid conflicting frameworks, fragmented infrastructure, or disruptive rewrites.

## Decision

GovSavi **preserves** its existing confirmed technology stack without substitution:

- **Mobile Application:** Flutter (Dart)
- **Backend Framework:** FastAPI on Python 3.12
- **Backend Architecture:** Modular monolith (`backend/app/modules/`) with versioned REST APIs (`backend/app/api/v1/`)
- **Primary Database:** Cloud Firestore
- **Authentication:** Firebase Authentication
- **AI Provider:** Google Gemini (accessed through controlled backend interfaces)
- **Deployment Platform:** Google Cloud Run
- **CI/CD:** GitHub Actions

The following alternative stacks are **explicitly excluded** and must not be introduced:

- Neon PostgreSQL or alternative SQL/NoSQL database engines
- SQLAlchemy or Alembic
- Keycloak or alternative authentication platforms

## Rationale

1. **Team alignment:** Existing directories (`backend/app/integrations/firebase/`, `backend/app/integrations/gemini/`, `infrastructure/firebase/`, `infrastructure/cloud-run/`, `apps/mobile/`) and team workflows already target the Firebase + FastAPI + Cloud Run + Flutter stack.
2. **Low operational overhead:** A FastAPI modular monolith on Cloud Run paired with managed Firebase Authentication and Cloud Firestore minimizes infrastructure complexity for a small team while supporting strict server-side security boundaries.
3. **Clear security model:** Retaining one database (Cloud Firestore) and one auth provider (Firebase Authentication) allows consistent enforcement of IAM least privilege, Firebase Emulator testing, atomic Firestore transactions for uniqueness registries, and clear separation between login authentication and verified legal identity.

## Consequences

- Database access, transaction helpers, and schema version registries will live in `backend/app/db/` tailored to Cloud Firestore, with local testing via the Firebase Emulator Suite.
- All citizen security, privacy, identity verification, fraud prevention, and delegation controls must be implemented in Python/FastAPI modules on top of Cloud Firestore rather than delegating access control to client-side Firestore SDK calls or external IAM brokers.
- Any future change to core platform technologies requires a new superseding ADR and explicit team approval.
