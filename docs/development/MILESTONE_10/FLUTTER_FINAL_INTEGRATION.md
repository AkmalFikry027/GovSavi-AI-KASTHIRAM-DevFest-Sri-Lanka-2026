# Flutter Final Integration

## Source review

The five-tab shell remains Home, Services, GovAI, Activity, and Profile. The
existing GoRouter routes include Life Navigator, service details, and
Journey Planner. GovAI/Life Navigator service IDs navigate to catalogue details;
service details pass the same ID to Journey Planner. The selected accessibility
language is passed by feature repositories/controllers.

GovAI request/response and citation parsing, Life Navigator event/detection
parsing, and Journey Preview request/response parsing were inspected against the
primary contracts. Journey requests contain only `service_id` and `language`;
public repository calls use the API client's unauthenticated default. Invalid
responses are rejected as safe application exceptions. Retry/error/empty/loading
paths exist in feature state/screens. Failed live calls do not report mock
success.

`USE_LIVE_ASSISTANT_API`, `USE_LIVE_LIFE_NAVIGATOR_API`, and
`USE_LIVE_JOURNEY_PLANNER_API` default to false; mock repositories remain the
default. A shared client-side sensitive-input guard blocks obvious examples
before transport and the Life Navigator controller clears refused text from its
active query state.

## Verification boundary

These are source findings, not runtime verification. Flutter and Dart are not
installed, so repository/widget tests, analyzer, formatter, APK build and device
walkthrough are blocked. Cross-feature screen navigation is not runtime-proven.
The embedded backend also lacks Journey Preview, so the root Compose backend
cannot serve the full live journey until a separately approved reconciliation.
