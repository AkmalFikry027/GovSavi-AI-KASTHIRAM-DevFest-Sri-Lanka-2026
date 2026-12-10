# Embedded Journey Planner Integration

Compose and root CI both build/use `./backend`; the primary suite is run from the linked `GovSavi-milestone02/backend`. Before integration, root OpenAPI omitted `/api/v1/journeys/preview`, while primary registered it. Branches share `dev` ancestry but retain distinct feature commits; no merge/cherry-pick or branch switch was performed.

The primary implementation was inspected file by file. Root already supplied matching catalogue models/repository, public service discovery permission, dependency conventions and shared exception envelopes. Only the missing typed `CatalogService.get_service_with_fallbacks` projection was carried over. Journey module files, route dependency, API route and focused tests were then added; root router preserves existing route registrations. The OpenAPI test now explicitly asserts the new POST path.

Contract tests cover passport and birth copy, localized response, unknown/unpublished service (safe 404), malformed ID/language and extra citizen field (safe 422), catalogue outage (safe 503), no persistence, metadata/provenance and missing information. Response content is exclusively projected from the catalogue; no new official requirements are introduced.

Focused tests: 37 passed. Embedded full suite: 843 passed, 10 skipped. Runtime endpoint smoke via TestClient returned 200 for all three canonical service previews. The exact changes are in this branch commit; report handover includes hashes.
