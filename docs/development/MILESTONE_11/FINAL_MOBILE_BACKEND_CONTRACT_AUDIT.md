# Final Mobile Backend Contract Audit

Flutter source review and automated tests now pass under hosted CI (78 tests; Flutter 3.50.2). This does not establish live backend integration or device runtime behavior.

- Journey repository posts to `/journeys/preview`, producing `POST /api/v1/journeys/preview`, with exactly `service_id` and `language`. It makes guest requests and sends no citizen, NIC or account data.
- `JourneyPreview.fromJson` validates/maps `preview_id`, `persistent`, `service`, `steps`, `required_documents`, `selected_language`, `fallback_applied`, `provenance`, `verification_status`, `is_demo`, `disclaimer` and `missing_information`. Repository checks ensure response service ID and selected language match the request.
- Repository tests cover 404, 422 and 503 safe error envelopes. The expected sample request is `{"service_id":"srv_passport_ordinary","language":"en"}`.
- GovAI, Life Navigator and Journey Planner live-integration flags remain disabled by default; demo mode and mock repositories remain the app defaults. API base URL remains environment-configurable, defaulting to Android emulator host `http://10.0.2.2:8000/api/v1`.
- Loading, empty, error and content states; localization; navigation and the shared privacy preflight were source-reviewed and covered by relevant Flutter tests.

The hosted Android debug APK build passed. No app was installed on a physical device/emulator, and the Flutter app was not pointed at a running backend. Do not present this source and CI evidence as proof of a complete live client/backend journey.
