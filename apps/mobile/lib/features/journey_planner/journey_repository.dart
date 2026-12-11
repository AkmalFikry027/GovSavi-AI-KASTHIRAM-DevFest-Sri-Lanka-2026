import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/journey_planner/journey_models.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

abstract interface class JourneyPlannerRepository {
  Future<JourneyPreview> getPreview({
    required String serviceId,
    required String language,
  });
}

class MockJourneyPlannerRepository implements JourneyPlannerRepository {
  const MockJourneyPlannerRepository({
    this.simulatedDelay = const Duration(milliseconds: 120),
  });

  final Duration simulatedDelay;

  static const Map<String, _JourneyFixture> _fixtures = {
    'srv_passport_ordinary': _JourneyFixture(
      serviceId: 'srv_passport_ordinary',
      titles: {
        'en': 'Application for an All-Countries Sri Lankan Passport',
        'si':
            'සියලු රටවල් සඳහා වලංගු ශ්‍රී ලාංකික විදේශ ගමන් බලපත්‍රය අයදුම් කිරීම',
        'ta': 'அனைத்து நாடுகளுக்குமான இலங்கை கடவுச்சீட்டு விண்ணப்பம்',
      },
      departments: {
        'en': 'Department of Immigration and Emigration',
        'si': 'ආගමන හා විගමන දෙපාර්තමේන්තුව',
        'ta': 'குடிவரவு மற்றும் குடியகல்வு திணைக்களம்',
      },
      sourceName:
          'Department of Immigration and Emigration — Issue of Passports',
      sourceUrl: 'https://www.immigration.gov.lk/pages_e.php?id=8',
      lastReviewedDate: '2026-12-08',
      verificationStatus: JourneySourceVerificationStatus.verifiedOfficial,
      documents: [
        _JourneyDocumentFixture(
          id: 'doc_nic',
          names: {
            'en': 'National Identity Card (Original and clear copy)',
            'si': 'ජාතික හැඳුනුම්පත (මුල් පිටපත සහ පැහැදිලි පිටපත)',
            'ta': 'தேசிய அடையாள அட்டை (மூலமும் தெளிவான பிரதியும்)',
          },
        ),
        _JourneyDocumentFixture(
          id: 'doc_birth_cert',
          names: {
            'en': 'Original Birth Certificate',
            'si': 'මුල් උප්පැන්න සහතිකය',
            'ta': 'மூல பிறப்புச் சான்றிதழ்',
          },
        ),
        _JourneyDocumentFixture(
          id: 'doc_photo_receipt',
          names: {
            'en': 'Digital Studio Photograph Acknowledgement Receipt',
            'si': 'ඩිජිටල් ඡායාරූප ලැබීම් පිළිගැනීමේ රිසිට්පත',
            'ta': 'டிஜிட்டல் புகைப்பட ஒப்புதல் ரசீது',
          },
        ),
      ],
      steps: [
        _JourneyStepFixture(
          'Prepare the application',
          'Complete the current passport application form and obtain the photo studio acknowledgement.',
        ),
        _JourneyStepFixture(
          'Gather supporting documents',
          'Bring the original birth certificate and NIC with photocopies, any current passport with a biodata-page copy, and supporting documents where applicable.',
        ),
        _JourneyStepFixture(
          'Submit and pay',
          'Submit the completed application at the Department head office, a listed regional office, or a Sri Lankan mission. Pay the applicable normal or urgent fee.',
        ),
        _JourneyStepFixture(
          'Receive the passport',
          'The Department lists 30 working days for normal service and same-day service for urgent applications. Confirm the current collection instructions when applying.',
        ),
      ],
    ),
    'srv_birth_certificate_copy': _JourneyFixture(
      serviceId: 'srv_birth_certificate_copy',
      titles: {
        'en': 'Issuance of Certified Copy of Birth Certificate',
        'si': 'උප්පැන්න සහතිකයේ සහතික කළ පිටපතක් ලබා ගැනීම',
        'ta': 'பிறப்புச் சான்றிதழின் சான்றளிக்கப்பட்ட பிரதியைப் பெறுதல்',
      },
      departments: {
        'en': "Registrar General's Department",
        'si': 'රෙජිස්ට්‍රාර් ජනරාල් දෙපාර්තමේන්තුව',
        'ta': 'பதிவாளர் நாயகம் திணைக்களம்',
      },
      sourceName: "Registrar General's Department — Certified Copies",
      sourceUrl:
          'https://www.rgd.gov.lk/web/index.php/en/services/civil-registration/birth/obtain-certified-copies-translations',
      lastReviewedDate: '2026-12-08',
      verificationStatus: JourneySourceVerificationStatus.verifiedOfficial,
      steps: [
        _JourneyStepFixture(
          'Check record availability',
          'Check the e-BMD portal or the relevant Divisional Secretariat. If the record is not in e-BMD, apply through the Divisional Secretariat where it was originally registered.',
        ),
        _JourneyStepFixture(
          'Complete the application',
          'Submit accurate details in the online e-BMD application, or obtain and complete the current form from a Divisional Secretariat.',
        ),
        _JourneyStepFixture(
          'Pay the applicable fee',
          'The RGD lists LKR 120 per copy when certificate details are known, or LKR 250 when a record search of up to two years is required. Online applicants receive a payment link.',
        ),
        _JourneyStepFixture(
          'Choose delivery or collection',
          'For local online applications, request postal delivery or collection at the relevant Divisional Secretariat. The RGD states this online process takes five working days.',
        ),
      ],
    ),
    'srv_nic_application': _JourneyFixture(
      serviceId: 'srv_nic_application',
      titles: {
        'en': 'National Identity Card (NIC) Application',
        'si': 'ජාතික හැඳුනුම්පත් (NIC) අයදුම් කිරීම',
        'ta': 'தேசிய அடையாள அட்டை (NIC) விண்ணப்பம்',
      },
      departments: {
        'en': 'Department for Registration of Persons',
        'si': 'පුද්ගලයන් ලියාපදිංචි කිරීමේ දෙපාර්තමේන්තුව',
        'ta': 'ஆட்களைப் பதிவு செய்யும் திணைக்களம்',
      },
      sourceName: 'Department for Registration of Persons official website',
      sourceUrl: 'https://drp.gov.lk/',
      lastReviewedDate: '2026-12-08',
      verificationStatus: JourneySourceVerificationStatus.unverified,
      steps: [
        _JourneyStepFixture(
          'Identify the application type',
          'Confirm with the Department whether the request is for a first NIC, replacement, or another service.',
        ),
        _JourneyStepFixture(
          'Check current official instructions',
          "Use the Department's current application form and checklist. This prototype does not verify required documents or fees.",
        ),
        _JourneyStepFixture(
          'Submit as instructed',
          'Submit the completed request using the channel specified by the Department or its authorized officials.',
        ),
        _JourneyStepFixture(
          'Confirm collection or follow-up',
          'Ask the Department or authorized official how to confirm status and receive the card.',
        ),
      ],
    ),
    'srv_senior_pension': _JourneyFixture(
      serviceId: 'srv_senior_pension',
      titles: {
        'en': 'Civil Service Retirement Pension Application',
        'si': 'රාජ්‍ය සේවා විශ්‍රාම වැටුප් අයදුම්පත',
        'ta': 'அரச சேவை ஓய்வூதிய விண்ணப்பம்',
      },
      departments: {
        'en': 'Department of Pensions',
        'si': 'විශ්‍රාම වැටුප් දෙපාර්තමේන්තුව',
        'ta': 'ஓய்வூதியத் திணைக்களம்',
      },
      sourceName: 'Department of Pensions official website',
      sourceUrl: 'https://www.pensions.gov.lk',
      lastReviewedDate: '2026-12-08',
      verificationStatus: JourneySourceVerificationStatus.unverified,
      steps: [
        _JourneyStepFixture(
          'Confirm the pension scheme and eligibility',
          "Contact the Department of Pensions and the relevant employing authority for current rules that apply to the person's service.",
        ),
        _JourneyStepFixture(
          'Obtain the current official checklist',
          'Use the current forms and document list issued by the responsible authority; the checklist previously shown in this prototype is unverified.',
        ),
        _JourneyStepFixture(
          'Submit through the instructed channel',
          'Follow the submission instructions provided by the Department or employing authority.',
        ),
        _JourneyStepFixture(
          'Confirm status and next actions',
          'Contact the responsible authority to confirm receipt, processing status, and any further requirements.',
        ),
      ],
    ),
  };

  @override
  Future<JourneyPreview> getPreview({
    required String serviceId,
    required String language,
  }) async {
    if (simulatedDelay > Duration.zero) {
      await Future<void>.delayed(simulatedDelay);
    }

    final fixture = _fixtures[serviceId];
    if (fixture == null) {
      throw const AppException(
        code: ApiErrorCode.resourceNotFound,
        message: 'Journey preview is unavailable for this service.',
        statusCode: 404,
      );
    }

    final normalizedLanguage = _normalizeLanguage(language);
    final fallbackApplied = normalizedLanguage != 'en' ||
        normalizedLanguage != language.toLowerCase();
    final steps = fixture.steps
        .asMap()
        .entries
        .map(
          (entry) => JourneyStep(
            order: entry.key + 1,
            title: entry.value.title,
            description: entry.value.description,
          ),
        )
        .toList()
      ..sort((left, right) => left.order.compareTo(right.order));
    final documents = fixture.documents
        .map(
          (document) => JourneyDocument(
            documentId: document.id,
            name: _localized(document.names, normalizedLanguage),
            isMandatory: true,
          ),
        )
        .toList(growable: false);
    final missingInformation = <JourneyMissingInformation>[
      if (steps.isEmpty) JourneyMissingInformation.applicationSteps,
      if (documents.isEmpty) JourneyMissingInformation.requiredDocuments,
    ];

    return JourneyPreview(
      previewReference: 'preview-$serviceId',
      service: JourneyServiceSummary(
        serviceId: fixture.serviceId,
        title: _localized(fixture.titles, normalizedLanguage),
        departmentName: _localized(fixture.departments, normalizedLanguage),
        sourceName: fixture.sourceName,
        sourceUrl: fixture.sourceUrl,
        lastReviewedDate: fixture.lastReviewedDate,
        verificationStatus: fixture.verificationStatus,
      ),
      steps: steps,
      requiredDocuments: documents,
      selectedLanguage: normalizedLanguage,
      fallbackApplied: fallbackApplied,
      isSyntheticDemo: true,
      isPersistent: false,
      missingInformation: missingInformation,
    );
  }

  String _normalizeLanguage(String language) {
    final normalized = language.toLowerCase();
    return const {'en', 'si', 'ta'}.contains(normalized) ? normalized : 'en';
  }

  String _localized(Map<String, String> values, String language) =>
      values[language] ?? values['en'] ?? '';
}

class ApiJourneyPlannerRepository implements JourneyPlannerRepository {
  ApiJourneyPlannerRepository(this._apiClient);

  final GovSaviApiClient _apiClient;
  static final RegExp _serviceIdPattern = RegExp(r'^[a-z0-9_-]{1,100}$');

  @override
  Future<JourneyPreview> getPreview({
    required String serviceId,
    required String language,
  }) async {
    if (!_serviceIdPattern.hasMatch(serviceId) ||
        !const {'en', 'si', 'ta'}.contains(language)) {
      throw const AppException(
        code: ApiErrorCode.invalidRequest,
        message: 'Journey preview request is invalid.',
        statusCode: 422,
      );
    }
    final response = await _apiClient.postJson(
      '/journeys/preview',
      body: {'service_id': serviceId, 'language': language},
    );
    final preview = JourneyPreview.fromJson(response);
    if (preview.service.serviceId != serviceId ||
        preview.selectedLanguage != language) {
      throw const AppException(
        code: ApiErrorCode.httpError,
        message: 'The server returned an invalid journey preview.',
      );
    }
    return preview;
  }
}

class _JourneyFixture {
  const _JourneyFixture({
    required this.serviceId,
    required this.titles,
    required this.departments,
    required this.sourceName,
    required this.sourceUrl,
    required this.lastReviewedDate,
    required this.verificationStatus,
    required this.steps,
    this.documents = const [],
  });

  final String serviceId;
  final Map<String, String> titles;
  final Map<String, String> departments;
  final String sourceName;
  final String sourceUrl;
  final String lastReviewedDate;
  final JourneySourceVerificationStatus verificationStatus;
  final List<_JourneyStepFixture> steps;
  final List<_JourneyDocumentFixture> documents;
}

class _JourneyStepFixture {
  const _JourneyStepFixture(this.title, this.description);

  final String title;
  final String description;
}

class _JourneyDocumentFixture {
  const _JourneyDocumentFixture({
    required this.id,
    required this.names,
  });

  final String id;
  final Map<String, String> names;
}

final journeyPlannerRepositoryProvider =
    Provider<JourneyPlannerRepository>((ref) {
  final config = ref.watch(appConfigProvider);
  if (config.useLiveJourneyPlannerApi) {
    return ApiJourneyPlannerRepository(ref.watch(apiClientProvider));
  }
  return const MockJourneyPlannerRepository();
});

final journeyPreviewProvider =
    FutureProvider.family<JourneyPreview, String>((ref, serviceId) {
  final repository = ref.watch(journeyPlannerRepositoryProvider);
  final language = ref.watch(accessibilitySettingsProvider).language.code;
  return repository.getPreview(serviceId: serviceId, language: language);
});
