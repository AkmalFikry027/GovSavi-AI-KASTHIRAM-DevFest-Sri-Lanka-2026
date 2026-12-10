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
Studio and an Android emulator are not configured on the verified machine.
Flutter currently detects Windows and browser devices, but no Android device.
Use a physical device or create an Android Virtual Device to verify app startup
and TalkBack behavior.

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
build compatibility with Java 25 has not been verified; use Java 17 locally to
match CI if a build reports a Gradle/JDK compatibility error.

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

The CI job runs these checks with Flutter 3.50.2 and Java 17. Local validation
with Flutter 3.50.2 and Java 25 completed dependency resolution, formatting,
analysis, all 78 Flutter tests, and an Android debug APK build. Analysis passed
with informational deprecation/style notices. The APK build succeeded after
placing `PUB_CACHE` on the same drive as the checkout. The built APK is at
`apps/mobile/build/app/outputs/flutter-apk/app-debug.apk`.

No Android device or emulator was available, so Android startup and TalkBack
behavior remain unverified. Sinhala and Tamil strings require native-language
review before they are represented as professionally verified government
translations.
