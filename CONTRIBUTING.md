# Contributing to GovSavi

Thank you for contributing to **GovSavi** ("Digital Government for Everyone"). Please follow these guidelines to keep the repository consistent, secure, and compatible with team workflows.

## 1. Repository Layout

The active repository layout is organized as follows (see `scripts/validate_scaffold.sh` for the validated directory list):

- `apps/mobile/` — Flutter mobile application (Dart, Material 3, Riverpod, GoRouter, ARB localization)
- `backend/` — FastAPI modular monolith (Python 3.12, versioned REST APIs under `backend/app/api/v1/`)
- `contracts/` — Shared API contracts, schemas, and fixtures
- `data/` — Multilingual knowledge content (`en`, `si`, `ta`), reusable form definitions, service catalogs, and **synthetic** demo data
- `design/` — Branding, wireframes, mockups, and UI references
- `docs/` — Architecture, requirements, security, privacy, database, API, testing, and ADR documentation
- `infrastructure/` — Firebase, Cloud Run, Docker, and monitoring configuration
- `scripts/` — Repository automation and scaffold validation scripts
- `tests/` — Cross-system integration and end-to-end tests

## 2. Confirmed Technology Stack

All contributions must preserve the confirmed technology decisions documented in [ADR 0001](docs/decisions/0001-preserve-existing-technology-stack.md):

- **Mobile:** Flutter
- **Backend:** FastAPI (Python 3.12, modular monolith, versioned REST APIs)
- **Database:** Cloud Firestore
- **Authentication:** Firebase Authentication
- **AI Provider:** Google Gemini
- **Deployment & CI/CD:** Google Cloud Run & GitHub Actions

Do not introduce alternative databases, ORMs, or authentication platforms (such as PostgreSQL, SQLAlchemy, Alembic, or Keycloak).

## 3. Scaffold Compatibility & Placeholder Conventions

Before submitting changes, run the repository scaffold validator:

```bash
bash scripts/validate_scaffold.sh
```

Keep these rules in mind:

- **Empty leaf directories** must contain an empty (0-byte) `.gitkeep` file.
- **Non-empty directories** (directories containing files or subdirectories) must **not** contain a `.gitkeep` file.
- Do not modify `scripts/validate_scaffold.sh` or `.github/workflows/ci.yml` unless explicitly approved by the team.

## 4. Security, Privacy & Synthetic Data Rules

- Never commit `.env` files, API keys, service-account JSON files, or secrets (see `.gitignore`).
- Never collect, store, or commit real citizen data, real NIC numbers, identity document scans, or biometric information. Use clearly labelled synthetic data only.
- Follow [Security Principles](docs/security/security-principles.md), [Privacy by Design](docs/privacy/privacy-by-design.md), and [Firestore Design Principles](docs/database/firestore-design-principles.md).
- Respect backend module boundaries in [Backend Foundation](docs/architecture/backend-foundation.md) to avoid duplicating responsibilities.

## 5. Multilingual & Accessibility Standards

- Support **Sinhala (`si`)**, **Tamil (`ta`)**, and **English (`en`)**.
- Design workflows for voice-first, low-literacy, elderly, rural, and assistive-technology users.
- Keep user-facing explanations plain, culturally appropriate, and clear that AI guidance is not an official government confirmation.

## 6. Testing & Architectural Decisions

- Place backend tests in `backend/tests/unit/`, `backend/tests/integration/`, `backend/tests/security/`, and `backend/tests/privacy/`.
- Record significant architectural or technology decisions in `docs/decisions/` using numbered ADRs.

## 7. Git Workflow

- Coordinate branch creation and pull request targeting (`dev` vs. `main`) with the team's active branching policy.
- Keep pull requests focused, small, and verified against `bash scripts/validate_scaffold.sh` (and automated tests once implemented).
