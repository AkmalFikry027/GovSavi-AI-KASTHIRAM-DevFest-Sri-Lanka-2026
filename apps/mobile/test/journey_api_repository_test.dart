import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/app/config/app_config.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/journey_planner/journey_models.dart';
import 'package:govsavi_mobile/features/journey_planner/journey_repository.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

const _passportResponse = <String, Object?>{
  'preview_id': 'journey-preview:srv_passport_ordinary:v2:en',
  'persistent': false,
  'service': {
    'service_id': 'srv_passport_ordinary',
    'department_id': 'dept_immigration',
    'department_name': 'Department of Immigration and Emigration',
    'title': 'Application for an All-Countries Sri Lankan Passport',
    'description': 'Passport service description',
    'record_version': 2,
    'verification_status': 'verified_official',
    'is_demo': true,
  },
  'steps': [
    {'step_number': 3, 'title': 'Third', 'description': 'Third step'},
    {'step_number': 7, 'title': 'Seventh', 'description': 'Seventh step'},
  ],
  'required_documents': [
    {
      'document_id': 'doc_optional',
      'name': 'Document',
      'description': null,
      'is_mandatory': false,
      'sample_available': true,
      'notes': null,
    },
  ],
  'selected_language': 'en',
  'fallback_applied': false,
  'provenance': {
    'source_name': 'Department source',
    'source_url': null,
    'last_reviewed_date': '2026-12-08',
    'review_due_date': null,
    'verification_status': 'verified_official',
    'source_references': [],
  },
  'is_demo': true,
  'disclaimer': 'DEMO ONLY: preview, not submitted.',
  'missing_information': ['source_references', 'future_code'],
};

const _birthCertificateResponse = <String, Object?>{
  'preview_id': 'journey-preview:srv_birth_certificate_copy:v2:en',
  'persistent': false,
  'service': {
    'service_id': 'srv_birth_certificate_copy',
    'department_id': 'dept_registrar_general',
    'department_name': "Registrar General's Department",
    'title': 'Issuance of Certified Copy of Birth Certificate',
    'description':
        'Request a certified copy of an already registered birth certificate. Availability, application routes, fees, and delivery options depend on the record being available in the e-BMD system.',
    'record_version': 2,
    'verification_status': 'verified_official',
    'is_demo': true,
  },
  'steps': [
    {
      'step_number': 1,
      'title': 'Check record availability',
      'description':
          'Check the e-BMD portal or the relevant Divisional Secretariat. If the record is not in e-BMD, apply through the Divisional Secretariat where it was originally registered.',
    },
    {
      'step_number': 2,
      'title': 'Complete the application',
      'description':
          'Submit accurate details in the online e-BMD application, or obtain and complete the current form from a Divisional Secretariat.',
    },
    {
      'step_number': 3,
      'title': 'Pay the applicable fee',
      'description':
          'The RGD lists LKR 120 per copy when certificate details are known, or LKR 250 when a record search of up to two years is required. Online applicants receive a payment link.',
    },
    {
      'step_number': 4,
      'title': 'Choose delivery or collection',
      'description':
          'For local online applications, request postal delivery or collection at the relevant Divisional Secretariat. The RGD states this online process takes five working days.',
    },
  ],
  'required_documents': <Object?>[],
  'selected_language': 'en',
  'fallback_applied': false,
  'provenance': {
    'source_name': "Registrar General's Department — Certified Copies",
    'source_url':
        'https://www.rgd.gov.lk/web/index.php/en/services/civil-registration/birth/obtain-certified-copies-translations',
    'last_reviewed_date': '2026-12-08',
    'review_due_date': '2027-03-08',
    'verification_status': 'verified_official',
    'source_references': [
      {
        'title': 'Obtaining Certified and Translated Copies of Certificates',
        'url':
            'https://www.rgd.gov.lk/web/index.php/en/services/civil-registration/birth/obtain-certified-copies-translations',
        'accessed_date': '2026-12-08',
      },
      {
        'title': 'Fees Under Births and Deaths Registration Act',
        'url':
            'https://www.rgd.gov.lk/web/index.php/en/services/civil-registration/birth/charges',
        'accessed_date': '2026-12-08',
      },
      {
        'title': 'Request Certified Copies Online',
        'url':
            'https://www.rgd.gov.lk/web/index.php/en/e-services/e-bmd/request-certified-copies-of-birth-marriage-and-death-certificates-online',
        'accessed_date': '2026-12-08',
      },
    ],
  },
  'is_demo': true,
  'disclaimer':
      'DEMO ONLY: This uses synthetic catalogue data. Preview only; no government application is created or submitted.',
  'missing_information': ['required_documents'],
};

void main() {
  const config = AppConfig(
    apiBaseUrl: 'http://127.0.0.1:8000/api/v1',
    isDemoMode: true,
  );

  test(
      'POSTs only service_id and language, as a guest, for supported languages',
      () async {
    for (final language in const ['en', 'si', 'ta']) {
      var tokenReaderCalled = false;
      final mockClient = MockClient((request) async {
        expect(request.method, 'POST');
        expect(request.url.path, '/api/v1/journeys/preview');
        expect(request.headers['content-type'], contains('application/json'));
        expect(request.headers['accept'], 'application/json');
        expect(request.headers.containsKey('authorization'), isFalse);
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        expect(body.keys.toSet(), {'service_id', 'language'});
        expect(body['service_id'], 'srv_passport_ordinary');
        expect(body['language'], language);
        expect(body.keys, isNot(contains('nic')));
        return http.Response(
          jsonEncode({
            ..._passportResponse,
            'selected_language': language,
            'fallback_applied': language != 'en',
          }),
          200,
        );
      });
      final repository = ApiJourneyPlannerRepository(
        GovSaviApiClient(
          config: config,
          httpClient: mockClient,
          readToken: () async {
            tokenReaderCalled = true;
            return 'configured-test-token';
          },
        ),
      );
      final preview = await repository.getPreview(
        serviceId: 'srv_passport_ordinary',
        language: language,
      );
      expect(preview.selectedLanguage, language);
      expect(tokenReaderCalled, isFalse);
    }
  });

  test('maps nested response fields and preserves step order and statuses',
      () async {
    final client = GovSaviApiClient(
      config: config,
      httpClient: MockClient((_) async => http.Response(
            jsonEncode({
              ..._passportResponse,
              'selected_language': 'si',
              'fallback_applied': true,
            }),
            200,
          )),
    );
    final preview = await ApiJourneyPlannerRepository(client).getPreview(
      serviceId: 'srv_passport_ordinary',
      language: 'si',
    );

    expect(preview.previewReference, startsWith('journey-preview:'));
    expect(preview.isPersistent, isFalse);
    expect(preview.steps.map((step) => step.order), [3, 7]);
    expect(preview.fallbackApplied, isTrue);
    expect(preview.isSyntheticDemo, isTrue);
    expect(preview.service.verificationStatus,
        JourneySourceVerificationStatus.verifiedOfficial);
    expect(preview.service.isDemo, isTrue);
    expect(preview.provenance?.sourceUrl, isNull);
    expect(preview.provenance?.reviewDueDate, isNull);
    expect(preview.provenance?.sourceReferences, isEmpty);
    expect(preview.requiredDocuments.single.description, isNull);
    expect(preview.requiredDocuments.single.notes, isNull);
    expect(preview.requiredDocuments.single.sampleAvailable, isTrue);
    expect(preview.disclaimer, 'DEMO ONLY: preview, not submitted.');
    expect(preview.missingInformation, [
      JourneyMissingInformation.sourceReferences,
      JourneyMissingInformation.unknown,
    ]);
  });

  test('maps the actual birth certificate preview without inventing documents',
      () {
    final preview = JourneyPreview.fromJson(_birthCertificateResponse);
    expect(preview.service.serviceId, 'srv_birth_certificate_copy');
    expect(preview.service.departmentId, 'dept_registrar_general');
    expect(preview.steps.map((step) => step.order), [1, 2, 3, 4]);
    expect(preview.requiredDocuments, isEmpty);
    expect(preview.missingInformation,
        [JourneyMissingInformation.requiredDocuments]);
    expect(preview.service.verificationStatus,
        JourneySourceVerificationStatus.verifiedOfficial);
    expect(preview.isSyntheticDemo, isTrue);
    expect(preview.disclaimer, startsWith('DEMO ONLY:'));
    expect(preview.provenance?.sourceReferences, hasLength(3));
  });

  test('maps populated provenance source references and accessed dates', () {
    final preview = JourneyPreview.fromJson(_birthCertificateResponse);
    final references = preview.provenance!.sourceReferences;

    expect(references, hasLength(3));
    expect(references.first.title,
        'Obtaining Certified and Translated Copies of Certificates');
    expect(references.first.url,
        contains('/obtain-certified-copies-translations'));
    expect(references.first.accessedDate, '2026-12-08');
    expect(references.last.title, 'Request Certified Copies Online');
    expect(references.last.accessedDate, '2026-12-08');
  });

  test('accepts an empty step list with the documented missing code', () {
    final preview = JourneyPreview.fromJson({
      ..._passportResponse,
      'steps': <Object?>[],
      'missing_information': ['application_steps'],
    });
    expect(preview.steps, isEmpty);
    expect(preview.missingInformation,
        [JourneyMissingInformation.applicationSteps]);
  });

  test('rejects missing or invalid required response fields', () {
    final service = _passportResponse['service']! as Map<String, Object?>;
    final provenance = _passportResponse['provenance']! as Map<String, Object?>;
    final malformedResponses = <Map<String, Object?>>[
      {..._passportResponse}..remove('preview_id'),
      {..._passportResponse, 'persistent': true},
      {..._passportResponse, 'is_demo': false},
      {..._passportResponse, 'disclaimer': ''},
      {..._passportResponse, 'required_documents': <Object?>[]},
      {
        ..._passportResponse,
        'provenance': {...provenance, 'verification_status': 'unverified'},
      },
      {..._passportResponse, 'steps': 'not-an-array'},
      {
        ..._passportResponse,
        'steps': [
          {'step_number': 2, 'title': 'Second', 'description': 'Second step'},
          {'step_number': 1, 'title': 'First', 'description': 'First step'},
        ],
      },
      {
        ..._passportResponse,
        'steps': [
          {'step_number': 1, 'title': 'First', 'description': 'First step'},
          {
            'step_number': 1,
            'title': 'Duplicate',
            'description': 'Duplicate step'
          },
        ],
      },
      {
        ..._passportResponse,
        'service': {...service, 'record_version': 0},
      },
      {
        ..._passportResponse,
        'provenance': {...provenance, 'source_url': 42},
      },
      {
        ..._passportResponse,
        'provenance': {...provenance, 'last_reviewed_date': 'not-a-date'},
      },
    ];

    for (final response in malformedResponses) {
      expect(
        () => JourneyPreview.fromJson(response),
        throwsA(isA<AppException>().having(
          (error) => error.code,
          'safe response error code',
          ApiErrorCode.httpError,
        )),
      );
    }
  });

  test('synthetic verification requires the demo disclosure', () {
    final service = _passportResponse['service']! as Map<String, Object?>;
    final provenance = _passportResponse['provenance']! as Map<String, Object?>;
    final preview = JourneyPreview.fromJson({
      ..._passportResponse,
      'service': {...service, 'verification_status': 'synthetic_demo'},
      'provenance': {...provenance, 'verification_status': 'synthetic_demo'},
      'is_demo': true,
    });

    expect(preview.verificationStatus,
        JourneySourceVerificationStatus.syntheticDemo);
    expect(preview.service.verificationStatus,
        JourneySourceVerificationStatus.syntheticDemo);
    expect(preview.isSyntheticDemo, isTrue);
  });

  test('rejects a preview for the wrong requested language', () async {
    final repository = ApiJourneyPlannerRepository(
      GovSaviApiClient(
        config: config,
        httpClient: MockClient((_) async => http.Response(
              jsonEncode(_passportResponse),
              200,
            )),
      ),
    );
    await expectLater(
      repository.getPreview(serviceId: 'srv_passport_ordinary', language: 'ta'),
      throwsA(isA<AppException>()),
    );
  });

  for (final status in [404, 422, 503]) {
    test('keeps HTTP $status error classification and details', () async {
      final code = switch (status) {
        404 => 'RESOURCE_NOT_FOUND',
        422 => 'INVALID_REQUEST',
        _ => 'SERVICE_UNAVAILABLE',
      };
      final client = GovSaviApiClient(
        config: config,
        httpClient: MockClient((_) async => http.Response(
              jsonEncode({
                'error': {
                  'code': code,
                  'message': 'Safe message',
                  'details': status == 422
                      ? [
                          {
                            'location': ['body', 0, 'service_id'],
                            'code': 'INVALID_VALUE',
                          }
                        ]
                      : [],
                },
                'request_id': 'req-safe',
              }),
              status,
            )),
      );
      await expectLater(
        client.postJson('/journeys/preview', body: {
          'service_id': 'srv_missing',
          'language': 'en',
        }),
        throwsA(isA<AppException>()
            .having(
              (error) => error.statusCode,
              'statusCode',
              status,
            )
            .having(
              (error) => error.code,
              'parsed error code',
              ApiErrorCode.fromWire(code),
            )),
      );
    });
  }

  test('rejects invalid service IDs before making a request', () async {
    var requestMade = false;
    final repository = ApiJourneyPlannerRepository(
      GovSaviApiClient(
        config: config,
        httpClient: MockClient((_) async {
          requestMade = true;
          return http.Response('{}', 200);
        }),
      ),
    );
    await expectLater(
      repository.getPreview(serviceId: 'invalid service id', language: 'en'),
      throwsA(isA<AppException>().having(
        (error) => error.code,
        'code',
        ApiErrorCode.invalidRequest,
      )),
    );
    expect(requestMade, isFalse);
  });

  test('malformed error body remains an HTTP error, not a network error',
      () async {
    final client = GovSaviApiClient(
      config: config,
      httpClient: MockClient((_) async => http.Response('not-json', 422)),
    );
    await expectLater(
      client.postJson('/journeys/preview', body: const {}),
      throwsA(isA<AppException>()
          .having((error) => error.statusCode, 'statusCode', 422)
          .having((error) => error.code, 'code', ApiErrorCode.httpError)),
    );
  });

  test('rejects non-object 2xx responses and missing required preview fields',
      () async {
    final nonObjectRepository = ApiJourneyPlannerRepository(
      GovSaviApiClient(
        config: config,
        httpClient: MockClient((_) async => http.Response('[]', 200)),
      ),
    );
    await expectLater(
      nonObjectRepository.getPreview(
        serviceId: 'srv_passport_ordinary',
        language: 'en',
      ),
      throwsA(isA<AppException>().having(
        (error) => error.code,
        'code',
        ApiErrorCode.httpError,
      )),
    );

    final missingFieldsRepository = ApiJourneyPlannerRepository(
      GovSaviApiClient(
        config: config,
        httpClient: MockClient((_) async => http.Response('{}', 200)),
      ),
    );
    await expectLater(
      missingFieldsRepository.getPreview(
        serviceId: 'srv_passport_ordinary',
        language: 'en',
      ),
      throwsA(isA<AppException>().having(
        (error) => error.code,
        'code',
        ApiErrorCode.httpError,
      )),
    );

    final mismatchedServiceRepository = ApiJourneyPlannerRepository(
      GovSaviApiClient(
        config: config,
        httpClient: MockClient((_) async => http.Response(
              jsonEncode(_passportResponse),
              200,
            )),
      ),
    );
    await expectLater(
      mismatchedServiceRepository.getPreview(
        serviceId: 'srv_birth_certificate_copy',
        language: 'en',
      ),
      throwsA(isA<AppException>().having(
        (error) => error.code,
        'code',
        ApiErrorCode.httpError,
      )),
    );
  });
}
