import 'dart:math';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/profile/account_models.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

/// Repository for Step 11 authenticated self-service account, profile,
/// synthetic identity assurance, deletion request, and session revocation APIs.
class AccountRepository {
  const AccountRepository(this._client);

  final GovSaviApiClient _client;

  Future<CitizenAccountModel> initializeAccount({
    required String preferredLanguage,
    String? preferredDisplayName,
    Map<String, bool>? accessibilityPreferences,
  }) async {
    final json = await _client.postJson(
      '/accounts/me',
      authenticated: true,
      body: {
        'preferred_language': preferredLanguage,
        if (preferredDisplayName != null)
          'preferred_display_name': preferredDisplayName,
        if (accessibilityPreferences != null)
          'accessibility_preferences': accessibilityPreferences,
      },
    );
    return CitizenAccountModel.fromJson(json);
  }

  Future<CitizenAccountModel> getOwnAccount() async {
    final json = await _client.getJson('/accounts/me', authenticated: true);
    return CitizenAccountModel.fromJson(json);
  }

  Future<CitizenProfileModel> updateProfile({
    required int expectedVersion,
    String? preferredDisplayName,
    String? preferredLanguage,
    Map<String, bool>? accessibilityPreferences,
  }) async {
    final body = <String, dynamic>{
      'expected_version': expectedVersion,
      if (preferredDisplayName != null)
        'preferred_display_name': preferredDisplayName,
      if (preferredLanguage != null) 'preferred_language': preferredLanguage,
      if (accessibilityPreferences != null)
        'accessibility_preferences': accessibilityPreferences,
    };
    final json = await _client.patchJson(
      '/accounts/me/profile',
      authenticated: true,
      body: body,
    );
    return CitizenProfileModel.fromJson(json);
  }

  Future<IdentityAssuranceModel> getIdentityAssurance() async {
    final json = await _client.getJson(
      '/accounts/me/identity-assurance',
      authenticated: true,
    );
    return IdentityAssuranceModel.fromJson(json);
  }

  /// Runs a synthetic verification simulation (`demo_success_v1` or `demo_rejection_v1`).
  /// Never submits real NIC/passport numbers or biometric data.
  Future<SimulatedVerificationModel> simulateIdentityVerification({
    required String scenarioId,
    String? operationId,
  }) async {
    final json = await _client.postJson(
      '/accounts/me/identity-assurance/simulations',
      authenticated: true,
      body: {
        'operation_id': operationId ?? generateUuidV4(),
        'scenario_id': scenarioId,
        'confirm_simulation': true,
      },
    );
    return SimulatedVerificationModel.fromJson(json);
  }

  Future<DeletionReceiptModel> requestAccountDeletion() async {
    final json = await _client.postJson(
      '/accounts/me/deletion-requests',
      authenticated: true,
      body: const {'confirm_deletion': true},
    );
    return DeletionReceiptModel.fromJson(json);
  }

  Future<void> revokeAllSessions() async {
    await _client.postJson(
      '/auth/sessions/revoke',
      authenticated: true,
      body: const {'confirm_all_sessions': true},
    );
  }

  static String generateUuidV4() {
    final rng = Random.secure();
    final bytes = List<int>.generate(16, (_) => rng.nextInt(256));
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    String hex(int start, int end) => bytes
        .sublist(start, end)
        .map((b) => b.toRadixString(16).padLeft(2, '0'))
        .join();
    return '${hex(0, 4)}-${hex(4, 6)}-${hex(6, 8)}-${hex(8, 10)}-${hex(10, 16)}';
  }
}

final accountRepositoryProvider = Provider<AccountRepository>((ref) {
  return AccountRepository(ref.watch(apiClientProvider));
});
