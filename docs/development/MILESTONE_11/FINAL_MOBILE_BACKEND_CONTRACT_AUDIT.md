# Final Mobile Backend Contract Audit

Source review only; Flutter/Dart tests have not yet run locally. Journey repository posts to `/journeys/preview`, yielding `/api/v1/journeys/preview`, with exactly `service_id` and `language`. It does not request authenticated headers and does not transmit citizen/NIC/account data. API-client default is guest. Service IDs and language are locally checked before transport.

`JourneyPreview.fromJson` validates the non-persistent flag, preview ID, service/department/version/status/demo fields, ordered steps, documents, supported language, fallback flag, provenance and source references, disclaimer and missing-information structure. It maps all requested contract fields. Repository checks response service ID and selected language match the request. 404, 422 and 503 safe envelopes are covered by Flutter repository tests in source.

AppConfig defaults all three live feature flags (GovAI, Life Navigator, Journey Planner) to false and defaults demo mode true. Mock repositories remain default. Shared client privacy preflight is present. Routes/screens expose loading, error, empty and content states; route wiring and localization are source-inspected. API base URL is environment-configurable with Android emulator default `http://10.0.2.2:8000/api/v1`.

This is not proof of Flutter compilation or end-to-end navigation. See Flutter CI report.
