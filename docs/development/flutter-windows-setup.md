# Flutter development setup on Windows

## Verified toolchain

The mobile CI workflow uses Flutter 3.50.2 (stable) and Java 17. The local
development environment was verified with Flutter 3.50.2 and Dart 3.14.2.
Flutter is installed under the user's home directory; ensure its `bin` directory
is on the user `PATH`:

```powershell
$flutterBin = "$env:USERPROFILE\flutter\bin"
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if (($userPath -split ";") -notcontains $flutterBin) {
    [Environment]::SetEnvironmentVariable("Path", "$userPath;$flutterBin", "User")
}
```

Open a new terminal after changing `PATH`, then verify:

```powershell
flutter --version
dart --version
flutter doctor -v
flutter devices
flutter emulators
```

The verified local Android SDK is 36.0.0 with build-tools 36.0.0 and accepted
licenses. The debug build also installed the Android 34 platform required by
the current Gradle configuration. Two API 35 AVDs are configured:
`GovSavi_Pixel_6a_API_35` and
`GovSavi_Pixel_6a_API_35_GoogleAPIs`. The latter was launched successfully,
detected as `emulator-5554`, and used to install and launch the current debug
APK. Start it with:

```powershell
flutter emulators --launch GovSavi_Pixel_6a_API_35_GoogleAPIs
flutter devices
```

The default API base URL is `http://10.0.2.2:8000/api/v1` on Android emulators
and `http://127.0.0.1:8000/api/v1` on other platforms. Override it with
`--dart-define=API_BASE_URL=http://<host>:8000/api/v1` when using a physical
device or a different backend host.

## Android build settings

The Android application uses namespace and application ID
`lk.govsavi.mobile`, Java/Kotlin bytecode target 17, and minimum SDK API 24. The
project's Gradle wrapper configuration is maintained in
`apps/mobile/android/gradle/wrapper/gradle-wrapper.properties`; Flutter supplies
the wrapper scripts and JAR when needed for a build.

Flutter 3.50.2 migrated the previous API 23 minimum to API 24. This compatibility
change excludes Android 6.0 devices; confirm that this support-floor increase is
acceptable before release.

CI uses Java 17. The local toolchain currently detects Java 25.0.2 and Gradle
9.5.0 (Kotlin 2.3.20); the debug APK built successfully with this JDK. The
build reports a forward-compatibility warning because the `record_android`
plugin still applies the Kotlin Gradle Plugin. `kotlin.incremental=false` is
set in `android/gradle.properties`; the current Windows debug build succeeds.

Windows Developer Mode is currently disabled. Nevertheless, the latest
`flutter pub get --offline` and debug APK build both succeeded, so the symlink
and Kotlin incremental issues are not blocking the verified workflow. Do not
change Windows settings unless a future plugin operation reports a symlink
error. If it does, enable Developer Mode or use an elevated terminal.

## Dependency and validation commands

From `apps/mobile/`:

```powershell
flutter pub get
dart format --output=none --set-exit-if-changed lib test
flutter analyze --no-fatal-infos
flutter test
flutter build apk --debug
```

The latest local validation with Flutter 3.50.2 and Dart 3.14.2 passed analysis,
all 96 Flutter tests, offline dependency resolution, and
`flutter build apk --debug --no-pub`. The APK was installed and launched on the
API 35 Google APIs emulator; the Home screen displayed a successful backend
health check (`v0.1.0`). Local Auth and Firestore emulators were also run with a
process-only `govsavi-d364e` configuration. A synthetic API smoke test passed
registration/login, own-account initialization/read, session revocation,
revoked-token rejection, and a fresh login. The emulators were stopped afterward.
This does not validate the Flutter UI's live sign-in flow or the current
production backend environment, whose Firebase project variables remain unset.
Automated widget tests cover localization and accessibility behavior; fluent
Sinhala/Tamil review and hands-on TalkBack/device accessibility checks remain
required. No approved Stitch UI reference files were present under `docs/` or
`apps/mobile/` for a visual comparison.
