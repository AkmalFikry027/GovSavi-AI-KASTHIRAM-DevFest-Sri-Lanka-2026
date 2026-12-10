import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/app/config/app_config.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/profile/account_repository.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

void main() {
  const config = AppConfig(
    apiBaseUrl: 'http://127.0.0.1:8000/api/v1',
    isDemoMode: true,
  );

  test('initializeAccount sends Bearer token and parses CitizenAccountModel',
      () async {
    final mockClient = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/accounts/me');
      expect(request.headers['Authorization'], 'Bearer test-token');
      return http.Response(
        jsonEncode({
          'citizen_id': '11111111-1111-4111-8111-111111111111',
          'account_status': 'active',
          'profile': {
            'preferred_display_name': 'Demo Citizen',
            'preferred_language': 'si',
            'accessibility_preferences': {'larger_text': true},
            'created_at': '2026-12-08T10:00:00Z',
            'updated_at': '2026-12-08T10:00:00Z',
            'version': 1,
          },
        }),
        201,
      );
    });

    final repo = AccountRepository(
      GovSaviApiClient(
        config: config,
        httpClient: mockClient,
        readToken: () async => 'test-token',
      ),
    );
    final account = await repo.initializeAccount(
      preferredLanguage: 'si',
      preferredDisplayName: 'Demo Citizen',
      accessibilityPreferences: const {'larger_text': true},
    );
    expect(account.accountStatus, 'active');
    expect(account.profile?.version, 1);
  });

  test('updateProfile maps 409 RESOURCE_CONFLICT to AppException.isConflict',
      () async {
    final mockClient = MockClient((request) async {
      expect(request.method, 'PATCH');
      return http.Response(
        jsonEncode({
          'error': {
            'code': 'RESOURCE_CONFLICT',
            'message': 'Stale version.',
            'details': [],
          },
          'request_id': 'req-409',
        }),
        409,
      );
    });

    final repo = AccountRepository(
      GovSaviApiClient(
        config: config,
        httpClient: mockClient,
        readToken: () async => 'test-token',
      ),
    );
    await expectLater(
      repo.updateProfile(expectedVersion: 1, preferredLanguage: 'ta'),
      throwsA(
          isA<AppException>().having((e) => e.isConflict, 'isConflict', true)),
    );
  });

  test('updateProfile sends display name with the versioned profile patch',
      () async {
    final mockClient = MockClient((request) async {
      expect(request.method, 'PATCH');
      expect(request.url.path, '/api/v1/accounts/me/profile');
      expect(request.headers['Authorization'], 'Bearer test-token');
      expect(
        jsonDecode(request.body),
        {
          'expected_version': 3,
          'preferred_display_name': 'Demo Citizen',
          'preferred_language': 'ta',
          'accessibility_preferences': {'larger_text': true},
        },
      );
      return http.Response(
        jsonEncode({
          'preferred_display_name': 'Demo Citizen',
          'preferred_language': 'ta',
          'accessibility_preferences': {'larger_text': true},
          'created_at': '2026-12-08T10:00:00Z',
          'updated_at': '2026-12-09T10:00:00Z',
          'version': 4,
        }),
        200,
      );
    });

    final repo = AccountRepository(
      GovSaviApiClient(
        config: config,
        httpClient: mockClient,
        readToken: () async => 'test-token',
      ),
    );
    final profile = await repo.updateProfile(
      expectedVersion: 3,
      preferredDisplayName: 'Demo Citizen',
      preferredLanguage: 'ta',
      accessibilityPreferences: const {'larger_text': true},
    );
    expect(profile.preferredDisplayName, 'Demo Citizen');
    expect(profile.version, 4);
  });

  test('simulateIdentityVerification sends UUIDv4 and confirm_simulation',
      () async {
    final mockClient = MockClient((request) async {
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      expect(body['confirm_simulation'], isTrue);
      expect(body['scenario_id'], 'demo_success_v1');
      expect((body['operation_id'] as String).length, 36);
      return http.Response(
        jsonEncode({
          'operation_id': body['operation_id'],
          'outcome': 'simulated_verified',
          'is_simulated': true,
          'currently_effective': true,
          'simulation_metadata': {'disclaimer': 'DEMO ONLY'},
        }),
        200,
      );
    });

    final repo = AccountRepository(
      GovSaviApiClient(
        config: config,
        httpClient: mockClient,
        readToken: () async => 'test-token',
      ),
    );
    final res = await repo.simulateIdentityVerification(
      scenarioId: 'demo_success_v1',
    );
    expect(res.outcome, 'simulated_verified');
    expect(res.isSimulated, isTrue);
  });

  test('revokeAllSessions handles 204 No Content', () async {
    final mockClient = MockClient((request) async {
      expect(request.url.path, '/api/v1/auth/sessions/revoke');
      return http.Response('', 204);
    });

    final repo = AccountRepository(
      GovSaviApiClient(
        config: config,
        httpClient: mockClient,
        readToken: () async => 'test-token',
      ),
    );
    await repo.revokeAllSessions();
  });
}
