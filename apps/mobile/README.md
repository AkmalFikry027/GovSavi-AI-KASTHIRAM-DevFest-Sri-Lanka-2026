# GovSavi Mobile

Flutter client for GovSavi.

## Signed Android release builds

Release builds require an approved Android keystore; debug signing is never used for
release artifacts. Configure either the ignored `android/key.properties` file with
`storeFile`, `storePassword`, `keyAlias`, and `keyPassword`, or provide the equivalent
`GOVSAVI_RELEASE_KEYSTORE_PATH`, `GOVSAVI_RELEASE_STORE_PASSWORD`,
`GOVSAVI_RELEASE_KEY_ALIAS`, and `GOVSAVI_RELEASE_KEY_PASSWORD` environment variables.
Never commit the keystore or signing passwords.

Build the APK with `flutter build apk --release`. The artifact is written to
`build/app/outputs/flutter-apk/app-release.apk`.
