# AGENTS.md — Coding Agent Instructions for GovSavi

This document defines mandatory rules for coding agents contributing to **GovSavi** ("Digital Government for Everyone").

> **Current Repository Status (updated 2026-12-07):** The FastAPI foundation and versioned health endpoint are implemented. Step 11 adds a local prototype account/authentication/authorization backend, Firestore repository adapters, Firebase token verification and session revocation, and explicitly synthetic identity-assurance flows. Ten local Auth/Firestore emulator scenarios pass; production Firebase use is not verified. Flutter initialization and client authentication remain **not yet implemented**.

## 1. Repository & Stack Preservation

- **Respect the existing repository structure.** Do not rename, remove, relocate, or duplicate existing directories or team-created files.
- **Follow the confirmed technology stack:**
  - Mobile: Flutter (Dart) under `apps/mobile/`
  - Backend: FastAPI with Python 3.12 under `backend/`
  - Architecture: Modular monolith with versioned REST APIs (`backend/app/api/v1/`)
  - Database: Cloud Firestore
  - Authentication: Firebase Authentication
  - AI Provider: Google Gemini
  - Deployment: Google Cloud Run
  - CI/CD: GitHub Actions
- **Do not introduce prohibited alternatives:** Never introduce Neon PostgreSQL, SQLAlchemy, Alembic, Keycloak, or alternative database/authentication platforms.
- **Implement only explicitly requested tasks.** Do not add speculative features, endpoints, or dependencies outside the current assignment.
- **Preserve existing team work.** Check `git status` and existing files before editing; never overwrite unrelated team work.

## 2. Security & Privacy Mandates

- **Never modify files outside the workspace.**
- **Never hardcode credentials or authentication secrets** (API keys, service-account JSON, signing keys, tokens, or passwords).
- **Never store secrets in documentation, comments, fixtures, or commit history.**
- **Never commit real citizen information**, real NIC numbers, real identity documents, or biometric data.
- **Use synthetic data only during development and testing** (e.g., `data/demo/`), clearly labelled as simulated.
- **Never expose service-account credentials to the mobile application** (`apps/mobile/`).
- **Avoid logging sensitive information** (tokens, NIC values, personal attributes, raw document images/text, or unredacted citizen transcripts).
- **Enforce server-side authentication, authorization, and resource ownership** on every protected backend endpoint. Because the Firebase Admin SDK bypasses Firestore Security Rules, backend authorization must always be enforced independently.
- **Never give AI unrestricted access to citizen records.** Access external AI and third-party providers only through controlled backend interfaces (`backend/app/integrations/`) with data minimization and output validation.

## 3. Inclusivity, Accessibility & Language Requirements

- **Preserve multilingual support** across **Sinhala**, **Tamil**, and **English** (`si`, `ta`, `en`).
- **Preserve accessibility requirements** for elderly citizens, rural communities, citizens with limited digital literacy, and people requiring assistive technology (voice-first interaction, plain language, step-by-step guidance, accessible verification alternatives).

## 4. Engineering Quality, Testing & Documentation

- **Respect module boundaries** defined in `docs/architecture/backend-foundation.md`. Do not duplicate responsibilities across `auth`, `users`, `identity`, `verification`, `fraud`, `safety`, `privacy`, `delegation`, `notifications`, and `audit`.
- **Write automated tests for security-critical and privacy-critical functionality** in `backend/tests/security/`, `backend/tests/privacy/`, `backend/tests/unit/`, and `backend/tests/integration/`.
- **Document significant architectural decisions** as Architecture Decision Records (ADRs) in `docs/decisions/`.
- **Report security risks and unresolved requirements** clearly to the user/team rather than silently bypassing controls.

## 5. Scaffold & Git Discipline

- **Preserve scaffold conventions:** Run `bash scripts/validate_scaffold.sh` after structural changes. Empty leaf directories must contain a zero-byte `.gitkeep` file; non-empty directories must **not** contain `.gitkeep`. Do not weaken `scripts/validate_scaffold.sh` or `.github/workflows/ci.yml`.
- **Never commit, push, merge, rebase, or create Git branches without explicit user approval.** Keep changes local until the user explicitly instructs otherwise.
