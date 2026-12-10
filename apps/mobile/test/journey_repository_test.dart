import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/app/config/app_config.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/features/journey_planner/journey_models.dart';
import 'package:govsavi_mobile/features/journey_planner/journey_repository.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

void main() {
  const repository = MockJourneyPlannerRepository(
    simulatedDelay: Duration.zero,
  );

  test('returns ordered previews for catalogue-backed service IDs', () async {
    for (final serviceId in const [
      'srv_birth_certificate_copy',
      'srv_passport_ordinary',
      'srv_nic_application',
      'srv_senior_pension',
    ]) {
      final preview = await repository.getPreview(
        serviceId: serviceId,
        language: 'en',
      );

      expect(preview.service.serviceId, serviceId);
      expect(preview.steps, isNotEmpty);
      expect(
        preview.steps.map((step) => step.order).toList(),
        List<int>.generate(preview.steps.length, (index) => index + 1),
      );
      expect(preview.isSyntheticDemo, isTrue);
      expect(preview.isPersistent, isFalse);
      expect(preview.previewReference, 'preview-$serviceId');
    }
  });

  test('localizes catalogue names and marks English procedure fallback',
      () async {
    final english = await repository.getPreview(
      serviceId: 'srv_passport_ordinary',
      language: 'en',
    );
    final sinhala = await repository.getPreview(
      serviceId: 'srv_passport_ordinary',
      language: 'si',
    );
    final tamil = await repository.getPreview(
      serviceId: 'srv_passport_ordinary',
      language: 'ta',
    );

    expect(english.service.title, contains('Passport'));
    expect(english.fallbackApplied, isFalse);
    expect(
      english.requiredDocuments.map((document) => document.documentId).toList(),
      ['doc_nic', 'doc_birth_cert', 'doc_photo_receipt'],
    );
    expect(
      english.requiredDocuments.every((document) => document.isMandatory),
      isTrue,
    );
    expect(sinhala.service.title, contains('විදේශ'));
    expect(sinhala.fallbackApplied, isTrue);
    expect(sinhala.missingInformation, isEmpty);
    expect(tamil.service.title, contains('கடவுச்சீட்டு'));
    expect(tamil.fallbackApplied, isTrue);
    expect(sinhala.requiredDocuments.first.name, contains('හැඳුනුම්පත'));
    expect(tamil.requiredDocuments.first.name, contains('அடையாள அட்டை'));
  });

  test('reports absent document lists without inventing requirements',
      () async {
    final preview = await repository.getPreview(
      serviceId: 'srv_nic_application',
      language: 'en',
    );

    expect(preview.requiredDocuments, isEmpty);
    expect(
      preview.missingInformation,
      contains(JourneyMissingInformation.requiredDocuments),
    );
  });

  test('falls back to English for unsupported language codes', () async {
    final preview = await repository.getPreview(
      serviceId: 'srv_senior_pension',
      language: 'fr',
    );

    expect(preview.selectedLanguage, 'en');
    expect(preview.fallbackApplied, isTrue);
  });

  test('rejects services outside the mock catalogue', () async {
    await expectLater(
      repository.getPreview(
        serviceId: 'unknown-service',
        language: 'en',
      ),
      throwsA(
        isA<AppException>().having(
          (error) => error.isNotFound,
          'not found',
          isTrue,
        ),
      ),
    );
  });

  test('uses the mock repository unless live mode is explicitly enabled', () {
    const config = AppConfig(
      apiBaseUrl: 'http://127.0.0.1:8000/api/v1',
      isDemoMode: true,
    );
    final container = ProviderContainer(
      overrides: [appConfigProvider.overrideWithValue(config)],
    );
    addTearDown(container.dispose);

    expect(config.useLiveJourneyPlannerApi, isFalse);
    expect(
      container.read(journeyPlannerRepositoryProvider),
      isA<MockJourneyPlannerRepository>(),
    );
  });

  test('explicit live mode selects the API repository', () {
    const config = AppConfig(
      apiBaseUrl: 'http://127.0.0.1:8000/api/v1',
      isDemoMode: true,
      useLiveJourneyPlannerApi: true,
    );
    final container = ProviderContainer(
      overrides: [appConfigProvider.overrideWithValue(config)],
    );
    addTearDown(container.dispose);

    expect(
      container.read(journeyPlannerRepositoryProvider),
      isA<ApiJourneyPlannerRepository>(),
    );
  });
}
