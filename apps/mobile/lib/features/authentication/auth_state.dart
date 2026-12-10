import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/features/authentication/firebase_auth_gateway.dart';

enum AuthSessionMode {
  unauthenticated,
  guest,
  authenticated,
}

@immutable
class AuthSessionState {
  const AuthSessionState({
    this.mode = AuthSessionMode.unauthenticated,
    this.email,
    this.displayName,
    this.isReady = false,
    this.sessionExpired = false,
  });

  final AuthSessionMode mode;
  final String? email;
  final String? displayName;
  final bool isReady;
  final bool sessionExpired;

  bool get hasEnteredApp => mode != AuthSessionMode.unauthenticated;
  bool get isGuest => mode == AuthSessionMode.guest;
  bool get isAuthenticated => mode == AuthSessionMode.authenticated;
}

class AuthSessionNotifier extends Notifier<AuthSessionState> {
  @override
  AuthSessionState build() {
    ref.listen(authStateProvider, (previous, next) {
      next.whenData((user) {
        if (user != null) {
          state = AuthSessionState(
            mode: AuthSessionMode.authenticated,
            email: user.email,
            displayName: user.displayName,
            isReady: true,
          );
        } else if (!state.isGuest) {
          state = AuthSessionState(
            isReady: true,
            sessionExpired: state.sessionExpired,
          );
        }
      });
    });
    return const AuthSessionState();
  }

  void continueAsGuest() {
    state = const AuthSessionState(
      mode: AuthSessionMode.guest,
      isReady: true,
    );
  }

  Future<void> signOut() async {
    await ref.read(authGatewayProvider).signOut();
    state = const AuthSessionState(isReady: true);
  }

  Future<void> expireSession() async {
    await ref.read(authGatewayProvider).signOut();
    state = const AuthSessionState(isReady: true, sessionExpired: true);
  }
}

final authSessionProvider =
    NotifierProvider<AuthSessionNotifier, AuthSessionState>(
  AuthSessionNotifier.new,
);
