# Receiving Teammate Final Checklist

- Review the M11 source/docs commit on `feature/govai-assistant-api`; confirm remote/local hash match.
- Inspect embedded Journey Preview route at `/api/v1/journeys/preview`, safe errors, catalogue projection and tests.
- Review hosted Flutter CI result; if not green, run `flutter pub get`, Dart formatting, analyze, tests and debug APK build on an SDK-enabled runner.
- Exercise birth, passport and pension flows on a device/emulator using mock/demo mode; verify error/loading/empty states and language rendering.
- Keep GovAI passport response fail-closed until a reviewed, version-bound authoritative record with a canonical catalogue reference and supported segments is approved.
- Keep production provider flags disabled until Firebase/Firestore/Gemini/Cloud Run behavior is approved and validated.
- Obtain human Sinhala/Tamil and accessibility review.
- Review and merge to `dev`/`main` only under team ownership. Do not include the pre-existing dirty README, master handover or Milestone 06–09 documents unintentionally.
