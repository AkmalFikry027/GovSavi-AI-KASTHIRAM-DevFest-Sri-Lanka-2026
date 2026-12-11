import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/app/config/app_config.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/services/catalog_repository.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  const config = AppConfig(
    apiBaseUrl: 'http://127.0.0.1:8000/api/v1',
    isDemoMode: true,
  );
  final cachedAt = DateTime.utc(2026, 12, 8, 10);
  final responseBody = jsonEncode({
    'items': [
      {
        'service_id': 'srv_passport',
        'department_id': 'dept_immigration',
        'department_name': 'Immigration Department',
        'category': 'identity_and_travel',
        'title': 'Passport service',
        'description': 'Apply for a passport',
        'processing_time': '30 working days',
        'is_free': false,
        'is_demo': true,
        'application_methods': ['in_person'],
        'source_name': 'Department of Immigration',
        'verification_status': 'verified_official',
        'last_reviewed_date': '2026-12-01',
        'selected_language': 'en',
        'fallback_applied': false,
      },
    ],
    'total': 1,
    'limit': 20,
    'offset': 0,
    'selected_language': 'en',
    'fallback_applied': false,
  });

  setUp(() => SharedPreferences.setMockInitialValues({}));

  test('uses the cached public catalogue when the API is offline', () async {
    var requestCount = 0;
    final repository = CatalogRepository(
      GovSaviApiClient(
        config: config,
        httpClient: MockClient((request) async {
          requestCount++;
          expect(
              request.url.queryParameters['department_id'], 'dept_immigration');
          if (requestCount == 1) return http.Response(responseBody, 200);
          throw const SocketException('offline');
        }),
      ),
      loadPreferences: SharedPreferences.getInstance,
      clock: () => cachedAt,
    );

    final online = await repository.listServices(
      departmentId: 'dept_immigration',
    );
    final offline = await repository.listServices(
      departmentId: 'dept_immigration',
    );

    expect(online.isOfflineCopy, isFalse);
    expect(offline.isOfflineCopy, isTrue);
    expect(offline.cachedAt, cachedAt.toLocal());
    expect(offline.items.single.serviceId, 'srv_passport');
  });
}
