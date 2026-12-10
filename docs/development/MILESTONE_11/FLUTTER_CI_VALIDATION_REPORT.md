# Flutter CI Validation Report

The root `.github/workflows/ci.yml` has a `flutter-mobile` job on `ubuntu-latest`, using `subosito/flutter-action@v2` on the stable channel. It runs from `apps/mobile` for pub dependency resolution, Dart format, `flutter analyze`, `flutter test`, and debug APK build. It does not pin an exact Flutter release. No production secret is referenced by this job; mock/demo defaults are used. The root Flutter workflow is only present on `feature/govai-assistant-api`.

Locally, `flutter` and `dart` are not installed. No local Flutter command/device test is claimed. GitHub Actions is available and the workflow permits `workflow_dispatch`; this branch validation is being dispatched after publication. Record its final run URL/status here and in the final report after it completes. If dispatch is unavailable/fails, status is `BLOCKED — FLUTTER/DART SDK UNAVAILABLE`.

Even a green hosted Flutter job proves automated SDK checks/build only; it does not prove device/emulator user journeys or production backend connectivity.
