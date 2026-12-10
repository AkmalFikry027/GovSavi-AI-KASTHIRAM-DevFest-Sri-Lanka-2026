import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/foundation.dart';

class FirebaseRuntime {
  const FirebaseRuntime._();

  static const projectId = String.fromEnvironment(
    'FIREBASE_PROJECT_ID',
    defaultValue: 'govsavi-d364e',
  );
  static const _apiKey = String.fromEnvironment('FIREBASE_API_KEY');
  static const _appId = String.fromEnvironment('FIREBASE_APP_ID');
  static const _messagingSenderId =
      String.fromEnvironment('FIREBASE_MESSAGING_SENDER_ID');
  static const useAuthEmulator = bool.fromEnvironment(
    'USE_FIREBASE_AUTH_EMULATOR',
    defaultValue: !kReleaseMode,
  );
  static const _authEmulatorPort = int.fromEnvironment(
    'FIREBASE_AUTH_EMULATOR_PORT',
    defaultValue: 19099,
  );

  static Future<void> initialize() async {
    if (Firebase.apps.isEmpty) {
      await Firebase.initializeApp(options: _options);
    }
    if (useAuthEmulator) {
      final host = !kIsWeb && defaultTargetPlatform == TargetPlatform.android
          ? '10.0.2.2'
          : '127.0.0.1';
      await FirebaseAuth.instance.useAuthEmulator(host, _authEmulatorPort);
    }
  }

  static FirebaseOptions get _options {
    if (useAuthEmulator) {
      return const FirebaseOptions(
        apiKey: 'demo-api-key',
        appId: '1:123456789000:android:govsavi-emulator',
        messagingSenderId: '123456789000',
        projectId: projectId,
      );
    }
    if (_apiKey.isEmpty || _appId.isEmpty || _messagingSenderId.isEmpty) {
      throw StateError(
        'Production Firebase client options are missing. Provide '
        'FIREBASE_API_KEY, FIREBASE_APP_ID, and FIREBASE_MESSAGING_SENDER_ID.',
      );
    }
    return const FirebaseOptions(
      apiKey: _apiKey,
      appId: _appId,
      messagingSenderId: _messagingSenderId,
      projectId: projectId,
    );
  }
}
