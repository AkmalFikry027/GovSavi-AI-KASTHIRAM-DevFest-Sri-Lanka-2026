import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/app/config/app_config.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/services/catalog_repository.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

void main() {
  const config = AppConfig(
    apiBaseUrl: 'http://127.0.0.1:8000/api/v1',
    isDemoMode: true,
  );

  test('getHealth parses valid HealthResponse', () async {
    final mockClient = MockClient((request) async {
      expect(request.url.path, '/api/v1/health');
      return http.Response(
        jsonEncode({'status': 'ok', 'service': 'GovSavi', 'version': '0.1.0'}),
        200,
      );
    });

    final client = GovSaviApiClient(config: config, httpClient: mockClient);
    final health = await client.getHealth();
    expect(health.isHealthy, isTrue);
    expect(health.version, '0.1.0');
  });

  test('API error envelope maps to AppException with request_id', () async {
    final mockClient = MockClient((request) async {
      return http.Response(
        jsonEncode({
          'error': {
            'code': 'RESOURCE_NOT_FOUND',
            'message': 'The requested resource was not found.',
            'details': [],
          },
          'request_id': 'req-123',
        }),
        404,
      );
    });

    final client = GovSaviApiClient(config: config, httpClient: mockClient);
    await expectLater(
      client.getJson('/services/missing'),
      throwsA(
        isA<AppException>()
            .having((e) => e.isNotFound, 'isNotFound', isTrue)
            .having((e) => e.requestId, 'requestId', 'req-123'),
      ),
    );
  });

  test('CatalogRepository parses ServiceListPage from /services', () async {
    final mockClient = MockClient((request) async {
      expect(request.url.queryParameters['lang'], 'si');
      return http.Response(
        jsonEncode({
          'items': [
            {
              'service_id': 'srv_passport_ordinary',
              'department_id': 'dept_immigration',
              'department_name': 'ආගමන හා විගමන දෙපාර්තමේන්තුව',
              'category': 'identity_and_travel',
              'title': 'ශ්‍රී ලංකා විදේශ ගමන් බලපත්‍රය',
              'description': 'සාමාන්‍ය විදේශ ගමන් බලපත්‍ර අයදුම්පත',
              'processing_time': 'වැඩ කරන දින 30',
              'is_free': false,
              'is_demo': true,
              'application_methods': ['in_person', 'online'],
              'source_name': 'Department of Immigration',
              'source_references': [],
              'verification_status': 'verified_official',
              'last_reviewed_date': '2026-12-08',
              'selected_language': 'si',
              'fallback_applied': false,
            }
          ],
          'total': 1,
          'limit': 20,
          'offset': 0,
          'selected_language': 'si',
          'fallback_applied': false,
        }),
        200,
        headers: {'content-type': 'application/json; charset=utf-8'},
      );
    });

    final repo = CatalogRepository(
      GovSaviApiClient(config: config, httpClient: mockClient),
    );
    final page = await repo.listServices(lang: 'si');
    expect(page.total, 1);
    expect(page.items.first.serviceId, 'srv_passport_ordinary');
    expect(page.selectedLanguage, 'si');
  });
}
