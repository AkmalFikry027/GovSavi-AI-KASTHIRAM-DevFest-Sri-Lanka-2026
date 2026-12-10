import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/app/config/app_config.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/life_navigator/life_navigator_models.dart';
import 'package:govsavi_mobile/features/life_navigator/life_navigator_repository.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

void main() {
  const config = AppConfig(
    apiBaseUrl: 'http://127.0.0.1:8000/api/v1',
    isDemoMode: true,
    useLiveLifeNavigatorApi: true,
  );

  group('LifeNavigatorPrivacyGuard', () {
    test('detects compact, spaced, hyphenated NICs and secret keywords', () {
      expect(
        LifeNavigatorPrivacyGuard.containsSensitiveInput('199012345678'),
        isTrue,
      );
      expect(
        LifeNavigatorPrivacyGuard.containsSensitiveInput('1990 1234 5678'),
        isTrue,
      );
      expect(
        LifeNavigatorPrivacyGuard.containsSensitiveInput('1990-1234-5678'),
        isTrue,
      );
      expect(
        LifeNavigatorPrivacyGuard.containsSensitiveInput('123456789V'),
        isTrue,
      );
      expect(
        LifeNavigatorPrivacyGuard.containsSensitiveInput('my otp is 4455'),
        isTrue,
      );
      expect(
        LifeNavigatorPrivacyGuard.containsSensitiveInput('password reset'),
        isTrue,
      );
      expect(
        LifeNavigatorPrivacyGuard.containsSensitiveInput('newborn baby'),
        isFalse,
      );
    });
  });

  group('LifeNavigator models JSON resilience', () {
    test(
        'handles absent fields and preserves IDs without inventing document names',
        () {
      final event = LifeEventModel.fromJson(const <String, dynamic>{
        'recommended_service_ids': [null, ' ', 'srv_passport_ordinary'],
      });
      expect(event.eventId, '');
      expect(event.category, LifeEventCategory.unknown);
      expect(event.recommendedServiceIds, ['srv_passport_ordinary']);

      final service = LifeNavigatorRecommendedService.fromJson(
        const <String, dynamic>{
          'service_id': 'srv_passport_ordinary',
          'required_document_ids': ['doc_nic', 'doc_photo_receipt'],
          'application_step_count': -3,
        },
      );
      expect(service.applicationStepCount, 0);
      expect(service.requiredDocumentIds, ['doc_nic', 'doc_photo_receipt']);
      expect(service.requiredDocuments, isEmpty);

      final result = LifeNavigatorGuidanceResult.fromJson(<String, dynamic>{
        'recommended_services': [
          {'service_id': 'srv_passport_ordinary', 'is_demo': true},
        ],
      });
      expect(result.isSimulated, isTrue);
      expect(result.matchedEvents, isEmpty);
    });
  });

  group('MockLifeNavigatorRepository', () {
    const repo = MockLifeNavigatorRepository(simulatedDelay: Duration.zero);

    test('lists three core life events in en, si, and ta', () async {
      for (final lang in ['en', 'si', 'ta']) {
        final events = await repo.listEvents(lang: lang);
        expect(events.length, 3);
        expect(events.map((e) => e.eventId), [
          'new_birth',
          'international_travel',
          'retirement',
        ]);
        for (final event in events) {
          expect(event.selectedLanguage, lang);
          expect(event.title, isNotEmpty);
          expect(event.description, isNotEmpty);
        }
      }
    });

    test('aligns recommendations with catalogue IDs and clarification options',
        () async {
      final birth = await repo.getGuidanceForEvent(
        eventId: 'new_birth',
        lang: 'en',
        clarifications: const {'birth_place': 'home'},
      );
      expect(birth.isSimulated, isTrue);
      final birthRec = birth.recommendedServices.single;
      expect(birthRec.serviceId, 'srv_birth_certificate_copy');
      expect(birthRec.departmentId, 'dept_registrar_general');
      expect(birthRec.applicationStepCount, 4);
      expect(birthRec.whyRelevant, contains('Divisional Secretariat'));

      final travel = await repo.getGuidanceForEvent(
        eventId: 'international_travel',
        lang: 'si',
        clarifications: const {'travel_passport_status': 'needs_nic'},
      );
      expect(travel.recommendedServices.first.serviceId, 'srv_nic_application');
      expect(
        travel.recommendedServices.first.departmentId,
        'dept_registration_of_persons',
      );
      expect(
          travel.recommendedServices.last.serviceId, 'srv_passport_ordinary');
      expect(
        travel.recommendedServices.last.requiredDocumentIds,
        ['doc_nic', 'doc_birth_cert', 'doc_photo_receipt'],
      );

      final retirement = await repo.getGuidanceForEvent(
        eventId: 'retirement',
        lang: 'ta',
        clarifications: const {'pension_stage': 'life_cert'},
      );
      expect(
        retirement.recommendedServices.single.serviceId,
        'srv_senior_pension',
      );
      expect(retirement.recommendedServices.single.applicationStepCount, 4);
    });

    test('detectLifeEvents handles empty results and blocks NIC-like inputs',
        () async {
      final empty = await repo.detectLifeEvents(
        query: 'gardening hobbies',
        lang: 'en',
      );
      expect(empty.matchedEvents, isEmpty);
      expect(empty.recommendedServices, isEmpty);
      expect(empty.privacyWarningTriggered, isFalse);

      final blocked = await repo.detectLifeEvents(
        query: 'My NIC is 1990 1234 5678 and OTP 1234',
        lang: 'en',
      );
      expect(blocked.privacyWarningTriggered, isTrue);
      expect(blocked.recommendedServices, isEmpty);
      expect(blocked.disclaimer.contains('1990'), isFalse);
    });
  });

  group('ApiLifeNavigatorRepository', () {
    test('blocks sensitive input before making network requests', () async {
      var httpCalled = false;
      final repo = ApiLifeNavigatorRepository(
        GovSaviApiClient(
          config: config,
          httpClient: MockClient((_) async {
            httpCalled = true;
            return http.Response('{}', 200);
          }),
        ),
      );
      final blocked = await repo.detectLifeEvents(
        query: 'passport 199012345678',
        lang: 'en',
      );
      expect(httpCalled, isFalse);
      expect(blocked.privacyWarningTriggered, isTrue);
    });

    test('listEvents and getGuidanceForEvent parse responses and map errors',
        () async {
      final requestedUris = <Uri>[];
      var eventListRequests = 0;
      final mockClient = MockClient((request) async {
        // Retain a request trace in hosted output if this fixture fails.
        // ignore: avoid_print
        print('Life Navigator mock request: ${request.method} ${request.url}');
        requestedUris.add(request.url);
        if (request.method == 'GET' && eventListRequests++ == 0) {
          // ignore: avoid_print
          print('Life Navigator mock selected event list response');
          return http.Response(
            jsonEncode({
              'items': [
                {
                  'event_id': 'new_birth',
                  'category': 'civil_registration',
                  'title': 'නව උපතක්',
                  'description': 'උපතක් සම්බන්ධ සිවිල් ලියාපදිංචි සේවා සොයන්න.',
                  'recommended_service_ids': ['srv_birth_certificate_copy'],
                  'selected_language': 'si',
                  'fallback_applied': false,
                }
              ],
              'total': 1,
              'selected_language': 'si',
              'fallback_applied': false,
            }),
            200,
          );
        }
        if (request.method == 'GET') {
          return http.Response(
            jsonEncode({
              'event_id': 'new_birth',
              'category': 'civil_registration',
              'title': 'A new birth',
              'description': 'Birth services',
              'recommended_service_ids': ['srv_birth_certificate_copy'],
              'selected_language': 'en',
              'fallback_applied': false,
            }),
            200,
          );
        }
        if (request.method == 'POST') {
          return http.Response(
            jsonEncode({
              'query': 'A new birth',
              'items': const <dynamic>[],
              'recommended_services': [
                {
                  'service_id': 'srv_birth_certificate_copy',
                  'title': 'Birth Certificate Copy',
                  'description': 'Copy request',
                  'department_id': 'dept_registrar_general',
                  'verification_status': 'verified_official',
                  'is_demo': true,
                  'required_document_ids': const <String>[],
                  'application_step_count': 4,
                }
              ],
              'selected_language': 'en',
              'fallback_applied': false,
              'disclaimer': 'Synthetic demo disclaimer',
            }),
            200,
          );
        }
        return http.Response('{}', 404);
      });

      final repo = ApiLifeNavigatorRepository(
        GovSaviApiClient(config: config, httpClient: mockClient),
      );
      late List<LifeEventModel> events;
      try {
        events = await repo.listEvents(lang: 'si');
      } on AppException catch (error) {
        fail('Event list request failed for $requestedUris: $error');
      }
      expect(events.single.eventId, 'new_birth');
      expect(events.single.category, LifeEventCategory.civilRegistration);
      expect(requestedUris.single.queryParameters['lang'], 'si');

      late LifeNavigatorGuidanceResult guidance;
      try {
        guidance = await repo.getGuidanceForEvent(
          eventId: 'new_birth',
          lang: 'en',
        );
      } on AppException catch (error) {
        fail('Guidance request failed for $requestedUris: $error');
      }
      expect(guidance.matchedEvents.single.eventId, 'new_birth');
      expect(
        guidance.recommendedServices.single.serviceId,
        'srv_birth_certificate_copy',
      );
      expect(requestedUris, hasLength(3));
      expect(requestedUris[1].queryParameters['lang'], 'en');

      final failingRepo = ApiLifeNavigatorRepository(
        GovSaviApiClient(
          config: config,
          httpClient: MockClient((_) async {
            return http.Response(
              jsonEncode({
                'error': {
                  'code': 'SERVICE_UNAVAILABLE',
                  'message': 'Backend unavailable',
                  'details': const <dynamic>[],
                },
                'request_id': 'req-ln-503',
              }),
              503,
            );
          }),
        ),
      );

      await expectLater(
        failingRepo.listEvents(lang: 'en'),
        throwsA(
          isA<AppException>()
              .having((e) => e.isOfflineOrUnavailable, 'offline', isTrue),
        ),
      );
    });
  });
}
