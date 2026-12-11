import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:govsavi_mobile/features/authentication/firebase_auth_gateway.dart';
import 'package:govsavi_mobile/features/authentication/sign_in_screen.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

void main() {
  testWidgets('registration validates email, password length, and confirmation',
      (tester) async {
    final gateway = _FakeAuthGateway();
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          authGatewayProvider.overrideWithValue(gateway),
          authStateProvider.overrideWith(
            (ref) => const Stream<AuthIdentity?>.empty(),
          ),
        ],
        child: const MaterialApp(
          locale: Locale('en'),
          localizationsDelegates: [AppLocalizations.delegate],
          supportedLocales: AppLocalizations.supportedLocales,
          home: SignInScreen(),
        ),
      ),
    );

    await tester.tap(find.text('New to GovSavi? Create an account'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextFormField).at(0), 'not-an-email');
    await tester.enterText(find.byType(TextFormField).at(1), 'short');
    await tester.enterText(find.byType(TextFormField).at(2), 'different');
    await tester.tap(find.text('Create account').last);
    await tester.pumpAndSettle();

    expect(find.text('Enter a valid email address.'), findsOneWidget);
    expect(find.text('Use at least 8 characters.'), findsOneWidget);
    expect(find.text('The passwords do not match.'), findsOneWidget);
    expect(gateway.createAccountCount, 0);
  });

  testWidgets('sign-in errors are shown in safe localized copy',
      (tester) async {
    final gateway = _FakeAuthGateway()
      ..failure = const AuthFailure(AuthFailureReason.invalidCredentials);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          authGatewayProvider.overrideWithValue(gateway),
          authStateProvider.overrideWith(
            (ref) => const Stream<AuthIdentity?>.empty(),
          ),
        ],
        child: const MaterialApp(
          locale: Locale('en'),
          localizationsDelegates: [AppLocalizations.delegate],
          supportedLocales: AppLocalizations.supportedLocales,
          home: SignInScreen(),
        ),
      ),
    );

    await tester.enterText(
        find.byType(TextFormField).first, 'user@example.test');
    await tester.enterText(
        find.byType(TextFormField).last, 'synthetic-password');
    await tester.tap(find.byType(ElevatedButton).last);
    await tester.pumpAndSettle();

    expect(find.text('The email or password is incorrect.'), findsOneWidget);
    expect(gateway.signInCount, 1);
  });
}

class _FakeAuthGateway implements AuthGateway {
  final _authEvents = StreamController<AuthIdentity?>.broadcast(sync: true);
  AuthFailure? failure;
  int createAccountCount = 0;
  int signInCount = 0;

  @override
  Stream<AuthIdentity?> get authStateChanges => _authEvents.stream;

  @override
  AuthIdentity? get currentUser => null;

  @override
  Future<void> createAccount({
    required String email,
    required String password,
  }) async {
    createAccountCount++;
    if (failure case final authFailure?) {
      throw authFailure;
    }
  }

  @override
  Future<void> signIn({
    required String email,
    required String password,
  }) async {
    signInCount++;
    if (failure case final authFailure?) {
      throw authFailure;
    }
  }

  @override
  Future<void> sendPasswordReset(String email) async {}

  @override
  Future<void> signOut() async {}

  @override
  Future<String?> readIdToken({bool forceRefresh = false}) async =>
      'synthetic-token';

  @override
  Future<void> reauthenticateWithPassword(String password) async {}
}
