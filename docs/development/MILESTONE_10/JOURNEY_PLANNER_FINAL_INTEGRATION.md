# Journey Planner Final Integration

## Primary backend

`POST /api/v1/journeys/preview` is registered on
`feature/milestone02-journey-planner`. The request accepts `service_id` and
optional `language` (`en`, `si`, `ta`, default `en`), rejects additional fields,
supports guests, and does not accept citizen state. The response is explicitly
non-persistent and contains service identity, ordered steps, documents,
provenance, verification/demo state, aggregate projected-field fallback,
localized disclaimer, and missing-information codes.

The Journey Preview fallback calculation was improved to use typed fallback
metadata from the existing catalogue service read; it no longer reaches into a
private repository or performs duplicate reads. Empty steps/documents remain
valid. Primary tests are included in the **897 passed / 10 skipped** full suite.

## Embedded backend

Journey Preview is **not available** in the embedded backend used by root Compose
and CI. A live TestClient request returned 404 with the safe shared
`RESOURCE_NOT_FOUND` envelope. Do not claim Compose exposes Journey Preview.

## Integration proposal (not applied)

Backend worktrees are linked but divergent and dirty. No file copying or
reconciliation was authorized. A receiving owner should review a minimal
file-by-file integration of:

1. `backend/app/modules/journeys/models.py` and `schemas.py`.
2. `backend/app/modules/journeys/service.py`, including projected fallback
   metadata compatibility with the destination `CatalogService`.
3. `backend/app/api/v1/journeys.py` and
   `backend/app/shared/dependencies/journeys.py`.
4. `backend/app/api/v1/router.py` route registration, preserving the embedded
   assistant and Life Navigator routers.
5. Journey API/service tests and OpenAPI registration assertions, preserving
   existing tests in both worktrees.
6. Journey API documentation and the cross-feature contract document.

After an approved integration, run focused tests, full Pytest, Ruff, Mypy,
scaffold validation, and `git diff --check` in the root/embedded backend. This
proposal is not evidence of availability and is not permission to reconcile.
