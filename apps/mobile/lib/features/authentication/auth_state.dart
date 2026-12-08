import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

enum AuthSessionMode {
  unauthenticated,
  guest,
  authenticated,
}

@immutable
class AuthSessionState {
  const AuthSessionState({
    this.mode = AuthSessionMode.unauthenticated,
    this.displayName,
    this.idToken,
  });

  final AuthSessionMode mode;
  final String? displayName;
  final String? idToken;

  bool get hasEnteredApp => mode != AuthSessionMode.unauthenticated;
  bool get isGuest => mode == AuthSessionMode.guest;
  bool get isAuthenticated => mode == AuthSessionMode.authenticated;
}

class AuthSessionNotifier extends Notifier<AuthSessionState> {
  @override
  AuthSessionState build() => const AuthSessionState();

  void continueAsGuest() {
    state = const AuthSessionState(mode: AuthSessionMode.guest);
  }

  /// Accepts a client-side Firebase ID token once Firebase Auth (`F09`) is bound.
  void setAuthenticatedSession({
    required String idToken,
    String? displayName,
  }) {
    state = AuthSessionState(
      mode: AuthSessionMode.authenticated,
      idToken: idToken,
      displayName: displayName,
    );
  }

  void signOut() {
    state = const AuthSessionState(mode: AuthSessionMode.unauthenticated);
  }
}

final authSessionProvider =
    NotifierProvider<AuthSessionNotifier, AuthSessionState>(
  AuthSessionNotifier.new,
);
