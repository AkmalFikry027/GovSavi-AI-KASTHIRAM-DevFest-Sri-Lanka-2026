import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/app/config/app_config.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/services/catalog_repository.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  SharedPreferences.setMockInitialValues({});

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

  test('DELETE supports authenticated 204 responses without a body', () async {
    final mockClient = MockClient((request) async {
      expect(request.method, 'DELETE');
      expect(request.url.path, '/api/v1/applications/drafts/draft-123');
      expect(request.headers['authorization'], 'Bearer test-token');
      return http.Response('', 204);
    });
    final client = GovSaviApiClient(
      config: config,
      httpClient: mockClient,
      readToken: () async => 'test-token',
    );

    expect(
      await client.deleteJson(
        '/applications/drafts/draft-123',
        authenticated: true,
      ),
      isEmpty,
    );
  });

  test('401 expires the session and irreversible requests are not retried',
      () async {
    var requestCount = 0;
    var unauthorizedCount = 0;
    final client = GovSaviApiClient(
      config: config,
      readToken: () async => 'test-token',
      onUnauthorized: () async {
        unauthorizedCount++;
      },
      httpClient: MockClient((request) async {
        requestCount++;
        return http.Response(
          jsonEncode({
            'error': {
              'code': 'AUTHENTICATION_REQUIRED',
              'message': 'Authentication is required.',
              'details': [],
            },
            'request_id': 'expired-1',
          }),
          401,
        );
      }),
    );

    await expectLater(
      client.postJson(
        '/applications/drafts',
        authenticated: true,
        body: const {'service_id': 'demo'},
      ),
      throwsA(isA<AppException>().having(
        (error) => error.isUnauthorized,
        'unauthorized',
        isTrue,
      )),
    );
    expect(requestCount, 1);
    expect(unauthorizedCount, 1);
  });

  test('rate-limit error exposes Retry-After without retrying', () async {
    var requestCount = 0;
    final client = GovSaviApiClient(
      config: config,
      httpClient: MockClient((request) async {
        requestCount++;
        return http.Response(
          jsonEncode({
            'error': {
              'code': 'RATE_LIMIT_EXCEEDED',
              'message': 'Too many requests.',
              'details': [],
            },
            'request_id': 'limited-1',
          }),
          429,
          headers: {'retry-after': '7'},
        );
      }),
    );

    await expectLater(
      client.getJson('/services'),
      throwsA(isA<AppException>()
          .having((error) => error.isRateLimited, 'rate limited', isTrue)
          .having(
            (error) => error.retryAfter,
            'retry after',
            const Duration(seconds: 7),
          )),
    );
    expect(requestCount, 1);
  });

  test('cancellation aborts a pending request explicitly', () async {
    final cancellation = ApiRequestCancellation();
    final client = GovSaviApiClient(
      config: config,
      httpClient: _BlockingClient(),
    );
    final pending = client.getJson('/services', cancellation: cancellation);
    cancellation.cancel();

    await expectLater(pending, throwsA(isA<ApiRequestCancelled>()));
  });

  test('shared error parser accepts string and list validation locations',
      () async {
    final client = GovSaviApiClient(
      config: config,
      httpClient: MockClient((request) async => http.Response(
            jsonEncode({
              'error': {
                'code': 'INVALID_REQUEST',
                'message': 'The request is invalid.',
                'details': [
                  {'location': 'body.service_id', 'code': 'INVALID_VALUE'},
                  {
                    'location': ['body', 0, 'service_id'],
                    'code': 'INVALID_VALUE'
                  },
                ],
              },
              'request_id': 'req-safe',
            }),
            422,
          )),
    );

    try {
      await client.postJson('/journeys/preview', body: const {});
      fail('Expected validation error');
    } on AppException catch (error) {
      expect(error.code, ApiErrorCode.invalidRequest);
      expect(error.statusCode, 422);
      expect(error.details.map((detail) => detail.location), [
        'body.service_id',
        'body.0.service_id',
      ]);
      expect(error.details.map((detail) => detail.code),
          ['INVALID_VALUE', 'INVALID_VALUE']);
    }
  });

  test('malformed or absent error details do not mask HTTP errors', () async {
    for (final details in [
      null,
      'malformed',
      [
        null,
        4,
        {'location': null}
      ]
    ]) {
      final client = GovSaviApiClient(
        config: config,
        httpClient: MockClient((request) async => http.Response(
              jsonEncode({
                'error': {
                  'code': 'INVALID_REQUEST',
                  'message': 'The request is invalid.',
                  'details': details,
                },
              }),
              422,
            )),
      );
      await expectLater(
        client.postJson('/journeys/preview', body: const {}),
        throwsA(isA<AppException>()
            .having((error) => error.statusCode, 'statusCode', 422)
            .having(
                (error) => error.code, 'code', ApiErrorCode.invalidRequest)),
      );
    }

    final missingDetailsClient = GovSaviApiClient(
      config: config,
      httpClient: MockClient((request) async => http.Response(
            jsonEncode({
              'error': {
                'code': 'INVALID_REQUEST',
                'message': 'The request is invalid.',
              },
            }),
            422,
          )),
    );
    await expectLater(
      missingDetailsClient.postJson('/journeys/preview', body: const {}),
      throwsA(isA<AppException>()
          .having((error) => error.statusCode, 'statusCode', 422)
          .having((error) => error.code, 'code', ApiErrorCode.invalidRequest)),
    );
  });

  test('rejects malformed and non-object successful responses on shared verbs',
      () async {
    for (final body in ['{malformed', '[]', 'null', '"text"']) {
      final client = GovSaviApiClient(
        config: config,
        httpClient: MockClient((request) async => http.Response(body, 200)),
      );
      await expectLater(
        client.getJson('/services'),
        throwsA(isA<AppException>().having(
          (error) => error.code,
          'invalid success response',
          ApiErrorCode.httpError,
        )),
      );
      await expectLater(
        client.postJson('/assistant/answers', body: const {}),
        throwsA(isA<AppException>().having(
          (error) => error.code,
          'invalid success response',
          ApiErrorCode.httpError,
        )),
      );
      await expectLater(
        client.patchJson('/accounts/me/profile', body: const {}),
        throwsA(isA<AppException>().having(
          (error) => error.code,
          'invalid success response',
          ApiErrorCode.httpError,
        )),
      );
    }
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

class _BlockingClient extends http.BaseClient {
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    final abortableRequest = request as http.AbortableRequest;
    await abortableRequest.abortTrigger;
    throw http.RequestAbortedException(request.url);
  }
}
