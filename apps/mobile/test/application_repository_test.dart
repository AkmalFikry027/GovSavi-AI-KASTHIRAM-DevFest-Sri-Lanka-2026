import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/app/config/app_config.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/applications/application_repository.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

void main() {
  const config = AppConfig(
    apiBaseUrl: 'http://127.0.0.1:8000/api/v1',
    isDemoMode: true,
  );

  test('form templates use the versioned catalogue contract', () async {
    final client = GovSaviApiClient(
      config: config,
      httpClient: MockClient((request) async {
        expect(request.method, 'GET');
        expect(request.url.path, '/api/v1/forms/templates');
        expect(request.url.queryParameters, {'service_id': 'srv_birth'});
        return http.Response(
            jsonEncode([
              {
                'template_id': 'demo_birth_certificate_v1',
                'service_id': 'srv_birth',
                'version': 1,
                'language': 'en',
                'titles': {
                  'en': 'Demonstration birth certificate application',
                  'si': 'උපත් සහතික නිරූපණ අයදුම්පත',
                  'ta': 'பிறப்புச் சான்றிதழ் செயல்விளக்க விண்ணப்பம்',
                },
                'sections': [],
                'fields': [],
                'disclaimers': {'en': 'Demonstration only.'},
              }
            ]),
            200,
            headers: {'content-type': 'application/json; charset=utf-8'});
      }),
    );

    final result =
        await ApplicationRepository(client).listTemplates('srv_birth');
    expect(result, hasLength(1));
    expect(result.single.templateId, 'demo_birth_certificate_v1');
  });

  test('draft creation sends only authenticated contract fields', () async {
    final client = GovSaviApiClient(
      config: config,
      readToken: () async => 'synthetic-test-token',
      httpClient: MockClient((request) async {
        expect(request.method, 'POST');
        expect(request.url.path, '/api/v1/applications/drafts');
        expect(request.headers['authorization'], 'Bearer synthetic-test-token');
        expect(jsonDecode(request.body), {
          'template_id': 'demo_passport_v1',
          'template_version': 1,
          'language': 'en',
          'answers': <String, dynamic>{},
        });
        return http.Response(
          jsonEncode({
            'draft_id': 'draft_demo_1',
            'owner_id': 'd63c4989-4214-4f22-8837-cdb070414886',
            'template_id': 'demo_passport_v1',
            'template_version': 1,
            'language': 'en',
            'answers': <String, dynamic>{},
            'status': 'draft',
            'version': 1,
            'activity': [],
            'document_progress': [],
            'created_at': '2026-12-11T00:00:00Z',
            'updated_at': '2026-12-11T00:00:00Z',
          }),
          201,
        );
      }),
    );

    final draft = await ApplicationRepository(client).createDraft(
      templateId: 'demo_passport_v1',
      templateVersion: 1,
      language: 'en',
    );
    expect(draft.id, 'draft_demo_1');
    expect(draft.version, 1);
  });

  test('simulated submission transmits the current version and idempotency key',
      () async {
    final client = GovSaviApiClient(
      config: config,
      readToken: () async => 'synthetic-test-token',
      httpClient: MockClient((request) async {
        expect(request.method, 'POST');
        expect(request.url.path,
            '/api/v1/applications/drafts/draft_demo_2/simulated-submission');
        expect(request.headers['authorization'], 'Bearer synthetic-test-token');
        expect(jsonDecode(request.body), {
          'expected_version': 7,
          'idempotency_key': 'synthetic-test-idempotency-key-0001',
        });
        return http.Response(
          jsonEncode({
            'receipt': {
              'receipt_id': 'demo_receipt_2',
              'draft_id': 'draft_demo_2',
              'service_id': 'srv_pension',
              'template_id': 'demo_pension_v1',
              'template_version': 1,
              'language': 'en',
              'submitted_draft_version': 7,
              'status': 'submitted_simulated',
              'label': 'DEMONSTRATION ONLY',
              'activity': [],
              'created_at': '2026-12-11T00:00:00Z',
              'updated_at': '2026-12-11T00:00:00Z',
            },
            'disclaimer': 'This is not a government submission.',
          }),
          201,
        );
      }),
    );

    final tracking = await ApplicationRepository(client).submit(
      draftId: 'draft_demo_2',
      expectedVersion: 7,
      idempotencyKey: 'synthetic-test-idempotency-key-0001',
    );
    expect(tracking.receipt.receiptId, 'demo_receipt_2');
    expect(tracking.receipt.submittedDraftVersion, 7);
  });
}
