# Flutter CI Validation Report

## Final hosted result

Run [48473602791](https://github.com/AkmalFikry027/GovSavi-AI-KASTHIRAM-DevFest-Sri-Lanka-2026/actions/runs/48473602791) passed all jobs on feature commit `b3e013a6a8aab5fb814552a5b9f4343cd7396180`.

- Flutter 3.50.2, Dart 3.14.2, Java 17, Gradle 9.5.0, Android Gradle Plugin 9.3.1 and Kotlin Gradle Plugin 2.4.20.
- Dependency resolution and Dart formatting passed.
- `flutter analyze --no-fatal-infos` passed with **34 informational findings**, all info level; zero warnings and zero errors. Findings are mostly Flutter 3.50 API deprecations and remain visible in CI.
- `flutter test`: **78 tests passed**.
- `flutter build apk --debug`: passed; produced `build/app/outputs/flutter-apk/app-debug.apk`.
- The backend container/security and repository scaffold jobs in the same run passed.

The job needs no production secrets. Android Gradle uses Java 17 and the compatible pinned toolchain. The Android project now has the root Gradle file Flutter uses to locate the v2 manifest, Gradle output routing, wrapper version properties and launcher vector resource.

## Earlier failures and fixes

Hosted runs exposed and resolved the `intl` constraint mismatch, 30 Dart formatting discrepancies, a raw `List` analyzer warning, widget/repository test failures, a missing root Android Gradle project file, Java 25 versus Gradle 8.7 incompatibility, outdated Android Gradle/Kotlin versions, a missing launcher icon, and missing Flutter build-output routing. The final run above validates the corrected tree.

This confirms hosted formatting, static analysis, automated Flutter tests, and Android APK packaging. It does not confirm installation/navigation on a physical device or emulator, production backend connectivity, or human Sinhala/Tamil and accessibility review. Flutter and Dart are not installed in the local environment.
