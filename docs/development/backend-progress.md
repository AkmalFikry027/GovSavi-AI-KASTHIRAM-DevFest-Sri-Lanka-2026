# Backend Progress Ledger

## Basis and current estimate

The `origin/dev` baseline at `685a6ad0c4a16d962f05f98103f9e0dd749f7d30` did not
contain this ledger. The 40.0% baseline below is reconstructed from the earlier
verification audit and checked against the code and tests on this branch. It is an
indicative estimate, not an owner-approved project rubric. The 44.9% figure from
the original mixed worktree is not used because that branch included unmerged,
uncommitted Life Navigator work.

Milestone 02 adds 5.0 percentage points for a catalogue-backed, non-persistent
Journey Planner preview. The current estimate is **45.0%**. No credit is included
for journey persistence, completion tracking, citizen-specific state, government
submission, payments, identity verification, notifications, or production
integrations.

## Weighted areas

| Backend area | Weight | Baseline credit | Current credit | Evidence and limits |
|---|---:|---:|---:|---|
| Core runtime and versioned API foundation | 10 | 5 | 5 | FastAPI application, API router, settings, health endpoint, shared error handling, and runtime tests. |
| Authentication and account lifecycle | 15 | 10 | 10 | Firebase token boundary, account/profile APIs, server-side authorization, Firestore adapters, and emulator/unit tests. Production Firebase use is not verified. |
| Government service catalogue | 10 | 8 | 8 | Catalogue models, localized projections, discovery APIs, in-memory and Firestore repositories, and tests. Production Firestore integration is not claimed. |
| Knowledge and GovAI assistant | 15 | 8 | 8 | Reviewed knowledge retrieval and assistant service/API foundation with tests. External AI production behavior is not credited. |
| Identity and verification | 10 | 5 | 5 | Explicitly synthetic verification and assurance flows with tests; no authoritative identity provider. |
| Privacy and safety controls | 10 | 1 | 1 | Implemented minimization, authorization boundaries, and AI input/safety tests; broader privacy workflows remain incomplete. |
| External integrations and persistence | 10 | 3 | 3 | Provider/repository adapters and isolated emulator evidence. No untested production integration is credited. |
| Journey Planner | 10 | 0 | 5 | Catalogue-backed preview only; no persistence, completion state, or citizen-specific journey. |
| Remaining backend service modules | 10 | 0 | 0 | Other domain workflows remain scaffolds or unimplemented. |
| **Total** | **100** | **40** | **45** | |

## Milestone 02 evidence

- `POST /api/v1/journeys/preview` projects a published catalogue record into an
  ordered, localized, explicitly non-persistent preview.
- The response carries catalogue provenance, verification and demo status,
  localized demo/preview disclaimers, fallback state, and missing-information
  indicators. Unknown and unpublished records share a safe not-found response.
- Milestone 03 completed the mobile integration contract handoff in
  `docs/api/journey-preview-mobile-integration.md`, documenting actual schemas,
  endpoint responses, catalogue examples, errors, authentication, and Flutter
  mappings. This is documentation completion only and adds no progress credit.
- Flutter live API integration is not implemented or runtime-verified. No
  persistent citizen journeys or application-submission capability exist.
- Focused journey/API/router tests: 33 passed.
- Full backend suite: 719 passed, 10 emulator tests skipped by default.
- Full Ruff lint, Ruff formatting, and Mypy passed. Scaffold validation and
  `git diff --check` passed.
- Firestore journey storage, persistence, citizen-specific steps, and production
  integrations were not implemented or tested and receive no credit.
- The current backend estimate remains **45.0%** (40.0% reconstructed baseline
  plus 5.0 percentage points for the Milestone 02 backend preview
  implementation). The documentation-only Milestone 03 handoff does not change
  this estimate and receives no Flutter integration/runtime credit.

## Outstanding work

Journey persistence, ownership and authorization for citizen-specific journeys,
step completion, lifecycle handling, and any external submission flow require
separate milestones and explicit acceptance criteria.
