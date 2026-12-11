import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

@immutable
class AuthIdentity {
  const AuthIdentity({
    required this.uid,
    this.email,
    this.displayName,
  });

  final String uid;
  final String? email;
  final String? displayName;
}

enum AuthFailureReason {
  invalidEmail,
  emailAlreadyInUse,
  weakPassword,
  invalidCredentials,
  tooManyRequests,
  network,
  recentLoginRequired,
  unknown,
}

class AuthFailure implements Exception {
  const AuthFailure(this.reason);

  final AuthFailureReason reason;
}

abstract interface class AuthGateway {
  Stream<AuthIdentity?> get authStateChanges;
  AuthIdentity? get currentUser;

  Future<void> createAccount({
    required String email,
    required String password,
  });
  Future<void> signIn({
    required String email,
    required String password,
  });
  Future<void> sendPasswordReset(String email);
  Future<void> signOut();
  Future<String?> readIdToken({bool forceRefresh = false});
  Future<void> reauthenticateWithPassword(String password);
}

class FirebaseAuthGateway implements AuthGateway {
  FirebaseAuthGateway(this._auth);

  final FirebaseAuth _auth;

  @override
  Stream<AuthIdentity?> get authStateChanges => _auth.authStateChanges().map(
        (user) => user == null
            ? null
            : AuthIdentity(
                uid: user.uid,
                email: user.email,
                displayName: user.displayName,
              ),
      );

  @override
  AuthIdentity? get currentUser {
    final user = _auth.currentUser;
    return user == null
        ? null
        : AuthIdentity(
            uid: user.uid,
            email: user.email,
            displayName: user.displayName,
          );
  }

  @override
  Future<void> createAccount({
    required String email,
    required String password,
  }) async {
    try {
      await _auth.createUserWithEmailAndPassword(
        email: email,
        password: password,
      );
    } on FirebaseAuthException catch (error) {
      throw AuthFailure(_mapFailure(error.code));
    }
  }

  @override
  Future<void> signIn({
    required String email,
    required String password,
  }) async {
    try {
      await _auth.signInWithEmailAndPassword(
        email: email,
        password: password,
      );
    } on FirebaseAuthException catch (error) {
      throw AuthFailure(_mapFailure(error.code));
    }
  }

  @override
  Future<void> sendPasswordReset(String email) async {
    try {
      await _auth.sendPasswordResetEmail(email: email);
    } on FirebaseAuthException catch (error) {
      throw AuthFailure(_mapFailure(error.code));
    }
  }

  @override
  Future<void> signOut() => _auth.signOut();

  @override
  Future<String?> readIdToken({bool forceRefresh = false}) async {
    try {
      return await _auth.currentUser?.getIdToken(forceRefresh);
    } on FirebaseAuthException catch (error) {
      throw AuthFailure(_mapFailure(error.code));
    }
  }

  @override
  Future<void> reauthenticateWithPassword(String password) async {
    final user = _auth.currentUser;
    final email = user?.email;
    if (user == null || email == null || email.isEmpty) {
      throw const AuthFailure(AuthFailureReason.invalidCredentials);
    }
    try {
      await user.reauthenticateWithCredential(
        EmailAuthProvider.credential(email: email, password: password),
      );
    } on FirebaseAuthException catch (error) {
      throw AuthFailure(_mapFailure(error.code));
    }
  }

  AuthFailureReason _mapFailure(String code) {
    return switch (code) {
      'invalid-email' => AuthFailureReason.invalidEmail,
      'email-already-in-use' => AuthFailureReason.emailAlreadyInUse,
      'weak-password' => AuthFailureReason.weakPassword,
      'wrong-password' ||
      'user-not-found' ||
      'invalid-credential' =>
        AuthFailureReason.invalidCredentials,
      'too-many-requests' => AuthFailureReason.tooManyRequests,
      'network-request-failed' => AuthFailureReason.network,
      'requires-recent-login' => AuthFailureReason.recentLoginRequired,
      _ => AuthFailureReason.unknown,
    };
  }
}

class AuthenticationRepository {
  const AuthenticationRepository(this._gateway);

  final AuthGateway _gateway;

  Stream<AuthIdentity?> get authStateChanges => _gateway.authStateChanges;
  AuthIdentity? get currentUser => _gateway.currentUser;

  Future<void> createAccount({
    required String email,
    required String password,
  }) =>
      _gateway.createAccount(email: email, password: password);

  Future<void> signIn({
    required String email,
    required String password,
  }) =>
      _gateway.signIn(email: email, password: password);

  Future<void> sendPasswordReset(String email) =>
      _gateway.sendPasswordReset(email);

  Future<void> signOut() => _gateway.signOut();

  Future<String?> readIdToken({bool forceRefresh = false}) =>
      _gateway.readIdToken(forceRefresh: forceRefresh);

  Future<void> reauthenticateWithPassword(String password) async {
    await _gateway.reauthenticateWithPassword(password);
    await _gateway.readIdToken(forceRefresh: true);
  }
}

final authGatewayProvider = Provider<AuthGateway>(
  (ref) => FirebaseAuthGateway(FirebaseAuth.instance),
);

final authRepositoryProvider = Provider<AuthenticationRepository>(
  (ref) => AuthenticationRepository(ref.watch(authGatewayProvider)),
);

final authStateProvider = StreamProvider<AuthIdentity?>(
  (ref) => ref.watch(authRepositoryProvider).authStateChanges,
);
