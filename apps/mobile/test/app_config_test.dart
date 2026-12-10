import 'package:flutter/foundation.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/app/config/app_config.dart';

void main() {
  test('uses the Android emulator host for Android local development', () {
    debugDefaultTargetPlatformOverride = TargetPlatform.android;
    addTearDown(() => debugDefaultTargetPlatformOverride = null);

    expect(
      AppConfig.fromEnvironment().apiBaseUrl,
      'http://10.0.2.2:8000/api/v1',
    );
  });

  test('uses localhost for desktop local development', () {
    debugDefaultTargetPlatformOverride = TargetPlatform.windows;
    addTearDown(() => debugDefaultTargetPlatformOverride = null);

    expect(
      AppConfig.fromEnvironment().apiBaseUrl,
      'http://127.0.0.1:8000/api/v1',
    );
  });
}
