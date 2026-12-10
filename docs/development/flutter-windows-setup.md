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

The local Android SDK is installed with command-line tools, platform tools,
Android platform 37, build-tools 36, and accepted Android SDK licenses. Android
Studio was not found in the common installation locations during the latest
check. The `GovSavi_Pixel_6a_API_35` AVD is configured, but its installed system
image is Android 37.2 (`x86_64`), not API 35. Launch it with
`flutter emulators --launch GovSavi_Pixel_6a_API_35`; then use `flutter devices`
to confirm it is available before verifying app startup and TalkBack behavior.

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

CI explicitly uses Temurin Java 17. The local Flutter diagnostic currently
detects Java 25 and reports the Android toolchain as available. Local Android
APK compilation with Java 25 succeeded previously. Use Java 17 locally to match
CI if a build reports a Gradle/JDK compatibility error.

When the checkout is on a different drive from the default Pub cache, set a
project-local cache on the checkout drive before resolving dependencies or
building. Kotlin incremental compilation on Windows can fail when plugin source
files and the Android project are on different drive roots:

```powershell
Set-Location apps/mobile
$env:PUB_CACHE = Join-Path $PWD ".pub-cache"
flutter pub get
```

## Dependency and validation commands

From `apps/mobile/`:

```powershell
flutter pub get
dart format --output=none --set-exit-if-changed lib test
flutter analyze --no-fatal-infos
flutter test
flutter build apk --debug
```

The CI job runs these checks with Flutter 3.50.2 and Java 17. The previous baseline validation with Flutter 3.50.2 and Java 25 completed
dependency resolution, formatting, analysis, all 78 Flutter tests, and an
Android debug APK build. Current source validation passes formatting, analysis,
and all 84 Flutter tests. The latest APK rebuild stopped before Gradle because
Windows reported that plugin builds require symlink support. Enable Windows
Developer Mode (or use an elevated terminal) before rebuilding. The prior
baseline APK is at
`apps/mobile/build/app/outputs/flutter-apk/app-debug.apk`.

The configured Android emulator booted successfully and is detected as Android
17/API 37. The current source has not yet been installed or launched there
because the APK rebuild was blocked. Sinhala and Tamil strings require
native-language review before they are represented as professionally verified
government translations.
