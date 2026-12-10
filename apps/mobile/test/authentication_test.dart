import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/features/authentication/firebase_auth_gateway.dart';

void main() {
  test('Firebase identity changes establish and clear authenticated sessions',
      () async {
    final gateway = _FakeAuthGateway();
    final container = ProviderContainer(
      overrides: [authGatewayProvider.overrideWithValue(gateway)],
    );
    addTearDown(container.dispose);
    final subscription = container.listen(authSessionProvider, (_, __) {});
    addTearDown(subscription.close);

    gateway.emit(
        const AuthIdentity(uid: 'synthetic-user', email: 'demo@example.test'));
    await Future<void>.delayed(Duration.zero);
    expect(container.read(authSessionProvider).isAuthenticated, isTrue);
    expect(container.read(authSessionProvider).email, 'demo@example.test');

    gateway.emit(null);
    await Future<void>.delayed(Duration.zero);
    expect(container.read(authSessionProvider).mode,
        AuthSessionMode.unauthenticated);
    expect(container.read(authSessionProvider).isReady, isTrue);
  });

  test('guest mode remains available when Firebase reports no user', () async {
    final gateway = _FakeAuthGateway();
    final container = ProviderContainer(
      overrides: [authGatewayProvider.overrideWithValue(gateway)],
    );
    addTearDown(container.dispose);
    final subscription = container.listen(authSessionProvider, (_, __) {});
    addTearDown(subscription.close);

    container.read(authSessionProvider.notifier).continueAsGuest();
    gateway.emit(null);
    await Future<void>.delayed(Duration.zero);

    expect(container.read(authSessionProvider).isGuest, isTrue);
    expect(container.read(authSessionProvider).hasEnteredApp, isTrue);
  });

  test('session expiry clears Firebase state and is distinguishable', () async {
    final gateway = _FakeAuthGateway();
    final container = ProviderContainer(
      overrides: [authGatewayProvider.overrideWithValue(gateway)],
    );
    addTearDown(container.dispose);
    final notifier = container.read(authSessionProvider.notifier);

    await notifier.expireSession();

    expect(gateway.signOutCount, 1);
    expect(container.read(authSessionProvider).isAuthenticated, isFalse);
    expect(container.read(authSessionProvider).sessionExpired, isTrue);
  });

  test('authentication repository requests a refreshed token after reauth',
      () async {
    final gateway = _FakeAuthGateway();
    final repository = AuthenticationRepository(gateway);

    await repository.reauthenticateWithPassword('synthetic-password');

    expect(gateway.lastReauthenticatedPassword, 'synthetic-password');
    expect(gateway.lastForceRefresh, isTrue);
  });
}

class _FakeAuthGateway implements AuthGateway {
  final _authEvents = StreamController<AuthIdentity?>.broadcast(sync: true);
  int signOutCount = 0;
  String? lastReauthenticatedPassword;
  bool? lastForceRefresh;

  void emit(AuthIdentity? identity) => _authEvents.add(identity);

  @override
  Stream<AuthIdentity?> get authStateChanges => _authEvents.stream;

  @override
  AuthIdentity? get currentUser => null;

  @override
  Future<void> createAccount({
    required String email,
    required String password,
  }) async {}

  @override
  Future<void> signIn({
    required String email,
    required String password,
  }) async {}

  @override
  Future<void> sendPasswordReset(String email) async {}

  @override
  Future<void> signOut() async {
    signOutCount++;
    emit(null);
  }

  @override
  Future<String?> readIdToken({bool forceRefresh = false}) async {
    lastForceRefresh = forceRefresh;
    return 'synthetic-token';
  }

  @override
  Future<void> reauthenticateWithPassword(String password) async {
    lastReauthenticatedPassword = password;
  }
}
