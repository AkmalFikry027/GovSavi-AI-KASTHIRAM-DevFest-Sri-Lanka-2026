import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/app/config/app_config.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/assistant/assistant_models.dart';
import 'package:govsavi_mobile/features/assistant/assistant_repository.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

void main() {
  const config = AppConfig(
    apiBaseUrl: 'http://127.0.0.1:8000/api/v1',
    isDemoMode: true,
    useLiveAssistantApi: true,
  );

  group('MockAssistantRepository', () {
    const repo = MockAssistantRepository(simulatedDelay: Duration.zero);

    test('returns simulated birth certificate guidance in en, si, and ta',
        () async {
      for (final lang in ['en', 'si', 'ta']) {
        final res = await repo.askQuestion(
          question: 'How do I get a birth certificate copy?',
          preferredLanguage: lang,
        );
        expect(res.isDemonstration, isTrue);
        expect(res.status, AssistantAnswerStatus.syntheticDemonstration);
        expect(res.language, lang);
        expect(res.suggestedServiceId, 'srv_birth_certificate_copy');
        expect(res.citations, isNotEmpty);
        expect(res.citations.first.isSyntheticDemo, isTrue);
        expect(res.limitations, isNotEmpty);
      }
    });

    test('returns passport, pension, and TIN service recommendations',
        () async {
      final passport = await repo.askQuestion(
        question: 'How to renew my passport?',
        preferredLanguage: 'en',
      );
      expect(passport.suggestedServiceId, 'srv_passport_ordinary');
      expect(passport.isFreeService, isFalse);

      final pension = await repo.askQuestion(
        question: 'Senior citizen pension details',
        preferredLanguage: 'si',
      );
      expect(pension.suggestedServiceId, 'srv_senior_pension');
      expect(pension.isFreeService, isTrue);

      final tin = await repo.askQuestion(
        question: 'How to register for TIN?',
        preferredLanguage: 'ta',
      );
      expect(tin.suggestedServiceId, 'srv_tin_registration');
      expect(tin.isFreeService, isTrue);
    });

    test('does not infer a service recommendation from broad keywords',
        () async {
      for (final question in [
        'My child was born yesterday. What should I know?',
        'I am planning travel next month.',
        'I have a general tax question.',
        'I am a senior citizen.',
      ]) {
        final answer = await repo.askQuestion(
          question: question,
          preferredLanguage: 'en',
        );
        expect(answer.suggestedServiceId, isNull, reason: question);
      }
    });

    test('rejects NIC-like or secret inputs without echoing sensitive text',
        () async {
      const sensitiveInput =
          'My NIC is 199012345678 and password is synthetic-passphrase-9x';
      final res = await repo.askQuestion(
        question: sensitiveInput,
        preferredLanguage: 'en',
      );
      expect(res.status, AssistantAnswerStatus.sensitiveInputRejected);
      expect(res.suggestedServiceId, isNull);
      expect(res.answer.contains('199012345678'), isFalse);
      expect(res.answer.contains('synthetic-passphrase-9x'), isFalse);
    });

    test('returns insufficientInformation fallback for unknown topics',
        () async {
      final res = await repo.askQuestion(
        question: 'Tell me about unrelated astronomy facts',
        preferredLanguage: 'en',
      );
      expect(res.status, AssistantAnswerStatus.insufficientInformation);
      expect(res.suggestedServiceId, isNull);
      expect(res.isDemonstration, isTrue);
    });
  });

  group('ApiAssistantRepository', () {
    test('blocks sensitive input before constructing an API request', () async {
      final mockClient = MockClient((_) async {
        fail('Sensitive input must not be sent to the API client.');
      });
      final repo = ApiAssistantRepository(
        GovSaviApiClient(config: config, httpClient: mockClient),
        isAuthenticated: true,
      );

      final result = await repo.askQuestion(
        question: 'My NIC is 199012345678 and email me at citizen@example.com',
        preferredLanguage: 'en',
      );
      expect(result.status, AssistantAnswerStatus.sensitiveInputRejected);
      expect(result.answer.contains('199012345678'), isFalse);
      expect(result.answer.contains('citizen@example.com'), isFalse);
    });

    test('posts AssistantRequest and parses grounded AssistantResponse',
        () async {
      final mockClient = MockClient((request) async {
        expect(request.method, 'POST');
        expect(request.url.path, '/api/v1/assistant/answers');
        expect(request.headers['Authorization'], 'Bearer fb-id-token');
        final payload = jsonDecode(request.body) as Map<String, dynamic>;
        expect(payload['question'], 'How do I renew my passport?');
        expect(payload['preferred_language'], 'si');
        expect(payload['service_id'], 'srv_passport_ordinary');
        expect(payload.containsKey('role'), isFalse);
        expect(payload.containsKey('citizen_id'), isFalse);

        return http.Response(
          jsonEncode({
            'answer': 'Grounded guidance from verified sources.',
            'language': 'si',
            'status': 'grounded_answer',
            'citations': [
              {
                'citation_id': 'c1',
                'segment_id': 'seg_1',
                'knowledge_id': 'k_1',
                'content_version': 2,
                'source_id': 'src_1',
                'source_title': 'Department of Immigration',
                'source_url': 'https://www.immigration.gov.lk',
                'verification_date': '2026-12-08',
                'content_language': 'si',
                'requested_language': 'si',
                'language_fallback': false,
                'classification': 'official_public',
                'is_synthetic_demo': false,
              }
            ],
            'limitations': ['Verify appointment slots online.'],
            'is_demonstration': false,
          }),
          200,
        );
      });

      final repo = ApiAssistantRepository(
        GovSaviApiClient(
          config: config,
          httpClient: mockClient,
          readToken: () async => 'fb-id-token',
        ),
        isAuthenticated: true,
      );

      final result = await repo.askQuestion(
        question: 'How do I renew my passport?',
        preferredLanguage: 'si',
        serviceId: 'srv_passport_ordinary',
      );
      expect(result.status, AssistantAnswerStatus.groundedAnswer);
      expect(result.isDemonstration, isFalse);
      expect(result.citations.length, 1);
      expect(result.citations.first.sourceTitle, 'Department of Immigration');
      expect(result.limitations.first, 'Verify appointment slots online.');
    });

    test('omits Authorization header in guest mode and maps 429/503 errors',
        () async {
      final mockClient = MockClient((request) async {
        expect(request.headers.containsKey('Authorization'), isFalse);
        return http.Response(
          jsonEncode({
            'error': {
              'code': 'RATE_LIMIT_EXCEEDED',
              'message': 'Too many questions. Wait a moment.',
              'details': [],
            },
            'request_id': 'req-429',
          }),
          429,
        );
      });

      final repo = ApiAssistantRepository(
        GovSaviApiClient(config: config, httpClient: mockClient),
        isAuthenticated: false,
      );

      await expectLater(
        repo.askQuestion(question: 'Passport?', preferredLanguage: 'en'),
        throwsA(
          isA<AppException>()
              .having((e) => e.statusCode, 'statusCode', 429)
              .having((e) => e.code, 'code', ApiErrorCode.rateLimitExceeded)
              .having((e) => e.requestId, 'requestId', 'req-429'),
        ),
      );
    });
  });
}
