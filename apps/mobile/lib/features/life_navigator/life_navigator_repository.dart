import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/core/privacy/sensitive_input_guard.dart';
import 'package:govsavi_mobile/features/life_navigator/life_navigator_models.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

/// Client-side defense-in-depth guard for Life Navigator free-text queries.
///
/// Pattern matching cannot guarantee complete PII/privacy detection on its own;
/// authoritative filtering and enforcement must also run server-side.
abstract final class LifeNavigatorPrivacyGuard {
  static final RegExp _oldNicPattern = RegExp(r'\b\d{9}\s*[vVxX]\b');
  static final RegExp _spacedTwelveDigits = RegExp(
    r'(?<!\d)(?:\d[\s-]?){12}(?!\d)',
  );
  static final RegExp _sensitiveKeywordPattern = RegExp(
    r'\b(?:password|passcode|pin|otp|cvv|secret|token|bearer)\b',
    caseSensitive: false,
  );

  static bool containsSensitiveInput(String input) {
    final trimmed = input.trim();
    if (trimmed.isEmpty) {
      return false;
    }
    return SensitiveInputGuard.containsSensitiveInput(trimmed) ||
        _oldNicPattern.hasMatch(trimmed) ||
        _spacedTwelveDigits.hasMatch(trimmed) ||
        _sensitiveKeywordPattern.hasMatch(trimmed);
  }

  static LifeNavigatorGuidanceResult privacyBlockedGuidance(String lang) {
    final normalized = _normalizeLang(lang);
    final message = switch (normalized) {
      'si' =>
        'පෞද්ගලිකත්ව ආරක්ෂාව: NIC අංක, මුරපද, OTP හෝ රහස්‍ය අංක ඇතුළත් නොකරන්න. ජීවිත අවස්ථාව පමණක් සඳහන් කරන්න.',
      'ta' =>
        'தனியுரிமை பாதுகாப்பு: NIC எண்கள், கடவுச்சொற்கள், OTP அல்லது ரகசிய விவரங்களை உள்ளிட வேண்டாம். வாழ்க்கை நிகழ்வை மட்டும் குறிப்பிடவும்.',
      _ =>
        'Privacy protection: Do not enter NIC numbers, passwords, OTPs, or secrets. Describe only the life event (e.g., birth, passport, retirement).',
    };
    return LifeNavigatorGuidanceResult(
      query: '',
      matchedEvents: const <LifeEventModel>[],
      recommendedServices: const <LifeNavigatorRecommendedService>[],
      selectedLanguage: normalized,
      fallbackApplied: false,
      disclaimer: message,
      isSimulated: true,
      privacyWarningTriggered: true,
    );
  }

  static String _normalizeLang(String lang) {
    switch (lang.toLowerCase()) {
      case 'si':
        return 'si';
      case 'ta':
        return 'ta';
      default:
        return 'en';
    }
  }
}

/// Repository abstraction for Life Navigator events and guidance.
abstract interface class LifeNavigatorRepository {
  bool get isLiveBackend;

  Future<List<LifeEventModel>> listEvents({required String lang});

  Future<LifeNavigatorGuidanceResult> getGuidanceForEvent({
    required String eventId,
    required String lang,
    Map<String, String> clarifications = const <String, String>{},
  });

  Future<LifeNavigatorGuidanceResult> detectLifeEvents({
    required String query,
    required String lang,
  });
}

/// API-backed Life Navigator repository aligned with `/api/v1/life-navigator/*`.
///
/// Activated only when `USE_LIVE_LIFE_NAVIGATOR_API=true` once the backend
/// Life Navigator routes are merged and verified.
class ApiLifeNavigatorRepository implements LifeNavigatorRepository {
  const ApiLifeNavigatorRepository(this._client);

  final GovSaviApiClient _client;

  @override
  bool get isLiveBackend => true;

  @override
  Future<List<LifeEventModel>> listEvents({required String lang}) async {
    final json = await _client.getJson(
      '/life-navigator/events',
      queryParameters: {'lang': lang},
    );
    _validateEnvelope(json, lang);
    final items = json['items'];
    if (items is! List || json['total'] is! int) _invalidResponse();
    for (final item in items) {
      _validateEvent(item, lang);
    }
    final rawItems = json['items'] as List<dynamic>? ?? const <dynamic>[];
    return rawItems
        .whereType<Map<String, dynamic>>()
        .map(LifeEventModel.fromJson)
        .toList(growable: false);
  }

  @override
  Future<LifeNavigatorGuidanceResult> getGuidanceForEvent({
    required String eventId,
    required String lang,
    Map<String, String> clarifications = const <String, String>{},
  }) async {
    final eventJson = await _client.getJson(
      '/life-navigator/events/$eventId',
      queryParameters: {'lang': lang},
    );
    _validateEvent(eventJson, lang);
    if (eventJson['event_id'] != eventId) _invalidResponse();
    final event = LifeEventModel.fromJson(eventJson);
    final detected = await detectLifeEvents(query: event.title, lang: lang);
    if (detected.matchedEvents.isEmpty) {
      return LifeNavigatorGuidanceResult(
        query: detected.query,
        matchedEvents: [event],
        recommendedServices: detected.recommendedServices,
        selectedLanguage: detected.selectedLanguage,
        fallbackApplied: detected.fallbackApplied,
        disclaimer: detected.disclaimer,
        isSimulated: detected.isSimulated,
      );
    }
    return detected;
  }

  @override
  Future<LifeNavigatorGuidanceResult> detectLifeEvents({
    required String query,
    required String lang,
  }) async {
    final trimmed = query.trim();
    if (LifeNavigatorPrivacyGuard.containsSensitiveInput(trimmed)) {
      return LifeNavigatorPrivacyGuard.privacyBlockedGuidance(lang);
    }
    final json = await _client.postJson(
      '/life-navigator/detect',
      body: <String, dynamic>{
        'query': trimmed,
        'lang': lang,
      },
    );
    _validateEnvelope(json, lang);
    if (json['query'] is! String ||
        json['disclaimer'] is! String ||
        (json['disclaimer'] as String).isEmpty ||
        json['items'] is! List ||
        json['recommended_services'] is! List) {
      _invalidResponse();
    }
    for (final event in json['items'] as List) {
      _validateEvent(event, lang);
    }
    for (final service in json['recommended_services'] as List) {
      if (service is! Map<String, dynamic> ||
          !_validId(service['service_id']) ||
          service['title'] is! String ||
          service['description'] is! String ||
          !_validId(service['department_id']) ||
          service['verification_status'] is! String ||
          service['is_demo'] is! bool ||
          service['required_document_ids'] is! List ||
          service['application_step_count'] is! int ||
          (service['application_step_count'] as int) < 0) {
        _invalidResponse();
      }
      if ((service['required_document_ids'] as List)
          .any((id) => !_validId(id))) {
        _invalidResponse();
      }
    }
    return LifeNavigatorGuidanceResult.fromJson(json);
  }

  static bool _validId(Object? value) =>
      value is String && RegExp(r'^[a-z0-9_-]{1,100}$').hasMatch(value);

  static void _validateEnvelope(Map<String, dynamic> json, String lang) {
    if (json['selected_language'] != lang ||
        json['fallback_applied'] is! bool) {
      _invalidResponse();
    }
  }

  static void _validateEvent(Object? value, String lang) {
    if (value is! Map<String, dynamic>) _invalidResponse();
    _validateEnvelope(value, lang);
    if (!_validId(value['event_id']) ||
        value['category'] is! String ||
        value['title'] is! String ||
        (value['title'] as String).isEmpty ||
        value['description'] is! String ||
        value['recommended_service_ids'] is! List) {
      _invalidResponse();
    }
    if ((value['recommended_service_ids'] as List).any((id) => !_validId(id))) {
      _invalidResponse();
    }
  }

  static Never _invalidResponse() => throw const AppException(
        code: ApiErrorCode.httpError,
        message: 'The server returned an invalid life navigator response.',
      );
}

/// Isolated local simulated Life Navigator repository used by default while
/// backend Life Navigator endpoints are not yet merged onto `origin/dev`.
class MockLifeNavigatorRepository implements LifeNavigatorRepository {
  const MockLifeNavigatorRepository({
    this.simulatedDelay = const Duration(milliseconds: 180),
  });

  final Duration simulatedDelay;

  @override
  bool get isLiveBackend => false;

  String _normLang(String lang) =>
      LifeNavigatorPrivacyGuard._normalizeLang(lang);

  String _pick(String lang, String en, String si, String ta) {
    return switch (lang) {
      'si' => si,
      'ta' => ta,
      _ => en,
    };
  }

  String _disclaimer(String lang) => _pick(
        lang,
        'Simulated informational guide only. Recommendations do not determine official eligibility or submit an application.',
        'මෙය ආදර්ශ තොරතුරු මඟපෙන්වීමක් පමණි. නිර්දේශ මඟින් නිල සුදුසුකම් තීරණය කිරීම හෝ අයදුම්පත් ඉදිරිපත් කිරීම සිදු නොවේ.',
        'இது மாதிரி தகவல் வழிகாட்டுதல் மட்டுமே. பரிந்துரைகள் அதிகாரப்பூர்வ தகுதியைத் தீர்மானிக்காது அல்லது விண்ணப்பத்தை சமர்ப்பிக்காது.',
      );

  @override
  Future<List<LifeEventModel>> listEvents({required String lang}) async {
    if (simulatedDelay > Duration.zero) {
      await Future<void>.delayed(simulatedDelay);
    }
    return _buildEvents(_normLang(lang));
  }

  @override
  Future<LifeNavigatorGuidanceResult> getGuidanceForEvent({
    required String eventId,
    required String lang,
    Map<String, String> clarifications = const <String, String>{},
  }) async {
    if (simulatedDelay > Duration.zero) {
      await Future<void>.delayed(simulatedDelay);
    }
    final l = _normLang(lang);
    final events = _buildEvents(l);
    final match = events.where((e) => e.eventId == eventId).toList();
    if (match.isEmpty) {
      return LifeNavigatorGuidanceResult(
        query: eventId,
        matchedEvents: const <LifeEventModel>[],
        recommendedServices: const <LifeNavigatorRecommendedService>[],
        selectedLanguage: l,
        fallbackApplied: false,
        disclaimer: _disclaimer(l),
        isSimulated: true,
      );
    }

    final event = match.first;
    return LifeNavigatorGuidanceResult(
      query: event.title,
      matchedEvents: [event],
      recommendedServices:
          _recommendationsForEvent(event.eventId, l, clarifications),
      selectedLanguage: l,
      fallbackApplied: false,
      disclaimer: _disclaimer(l),
      isSimulated: true,
    );
  }

  @override
  Future<LifeNavigatorGuidanceResult> detectLifeEvents({
    required String query,
    required String lang,
  }) async {
    if (simulatedDelay > Duration.zero) {
      await Future<void>.delayed(simulatedDelay);
    }
    final l = _normLang(lang);
    final trimmed = query.trim();

    if (LifeNavigatorPrivacyGuard.containsSensitiveInput(trimmed)) {
      return LifeNavigatorPrivacyGuard.privacyBlockedGuidance(l);
    }

    final lower = trimmed.toLowerCase();
    final events = _buildEvents(l);
    final matched = <LifeEventModel>[];

    if (_matchesBirth(lower, trimmed)) {
      matched.add(events[0]);
    }
    if (_matchesTravel(lower, trimmed)) {
      matched.add(events[1]);
    }
    if (_matchesRetirement(lower, trimmed)) {
      matched.add(events[2]);
    }

    final recommendations = <LifeNavigatorRecommendedService>[];
    final seenServiceIds = <String>{};
    for (final ev in matched) {
      for (final rec in _recommendationsForEvent(
          ev.eventId, l, const <String, String>{})) {
        if (seenServiceIds.add(rec.serviceId)) {
          recommendations.add(rec);
        }
      }
    }

    return LifeNavigatorGuidanceResult(
      query: trimmed,
      matchedEvents: matched,
      recommendedServices: recommendations,
      selectedLanguage: l,
      fallbackApplied: false,
      disclaimer: _disclaimer(l),
      isSimulated: true,
    );
  }

  bool _matchesBirth(String lower, String raw) =>
      lower.contains('birth') ||
      lower.contains('baby') ||
      lower.contains('child') ||
      lower.contains('newborn') ||
      raw.contains('උපත') ||
      raw.contains('බිළිඳ') ||
      raw.contains('උප්පැන්න') ||
      raw.contains('பிறப்பு') ||
      raw.contains('குழந்தை');

  bool _matchesTravel(String lower, String raw) =>
      lower.contains('travel') ||
      lower.contains('passport') ||
      lower.contains('abroad') ||
      lower.contains('visa') ||
      lower.contains('flight') ||
      raw.contains('ගමන්') ||
      raw.contains('විදේශ') ||
      raw.contains('பயணம்') ||
      raw.contains('கடவுச்சீட்டு') ||
      raw.contains('வெளிநாடு');

  bool _matchesRetirement(String lower, String raw) =>
      lower.contains('retire') ||
      lower.contains('pension') ||
      lower.contains('senior') ||
      raw.contains('විශ්‍රාම') ||
      raw.contains('ஓய்வு') ||
      raw.contains('ஓய்வூதியம்');

  List<LifeEventModel> _buildEvents(String l) {
    return [
      LifeEventModel(
        eventId: 'new_birth',
        category: LifeEventCategory.civilRegistration,
        title: _pick(l, 'Birth of a child', 'නව උපතක්', 'குழந்தை பிறப்பு'),
        description: _pick(
          l,
          'Register a birth and obtain certified Sri Lankan birth certificate copies.',
          'දරු උපතක් ලියාපදිංචි කර සහතික කළ උප්පැන්න සහතික පිටපත් ලබාගන්න.',
          'பிறப்பைப் பதிவு செய்து சான்றளிக்கப்பட்ட பிறப்புச் சான்றிதழ் நகல்களைப் பெறுங்கள்.',
        ),
        recommendedServiceIds: const ['srv_birth_certificate_copy'],
        selectedLanguage: l,
        fallbackApplied: false,
        clarificationQuestions: [
          LifeEventClarificationQuestion(
            questionId: 'birth_place',
            prompt: _pick(
              l,
              'Where did the birth take place?',
              'දරුවා උපත ලැබුවේ කොහේද?',
              'குழந்தை எங்கே பிறந்தது?',
            ),
            options: [
              LifeEventQuestionOption(
                optionId: 'hospital',
                label: _pick(l, 'Sri Lankan hospital', 'රෝහලක', 'மருத்துவமனை'),
              ),
              LifeEventQuestionOption(
                optionId: 'home',
                label: _pick(l, 'Home / Other', 'නිවසේ / වෙනත්', 'வீடு / பிற'),
              ),
            ],
          ),
        ],
      ),
      LifeEventModel(
        eventId: 'international_travel',
        category: LifeEventCategory.identityAndTravel,
        title: _pick(
          l,
          'International travel',
          'අන්තර්ජාතික ගමන්',
          'சர்வதேச பயணம்',
        ),
        description: _pick(
          l,
          'Prepare passport and national identity documents before travelling abroad.',
          'විදේශ ගමන් සඳහා විදේශ ගමන් බලපත්‍රය සහ හැඳුනුම්පත සූදානම් කරගන්න.',
          'வெளிநாட்டுப் பயணத்திற்கு முன் கடவுச்சீட்டு மற்றும் அடையாள ஆவணங்களைத் தயார் செய்யுங்கள்.',
        ),
        recommendedServiceIds: const [
          'srv_passport_ordinary',
          'srv_nic_application',
        ],
        selectedLanguage: l,
        fallbackApplied: false,
        clarificationQuestions: [
          LifeEventClarificationQuestion(
            questionId: 'travel_passport_status',
            prompt: _pick(
              l,
              'Do you already hold a valid Sri Lankan NIC?',
              'ඔබ සතුව වලංගු ජාතික හැඳුනුම්පතක් තිබේද?',
              'உங்களிடம் செல்லுபடியாகும் NIC உள்ளதா?',
            ),
            options: [
              LifeEventQuestionOption(
                optionId: 'has_nic',
                label: _pick(
                    l, 'Yes, NIC ready', 'ඔව්, NIC ඇත', 'ஆம், NIC உள்ளது'),
              ),
              LifeEventQuestionOption(
                optionId: 'needs_nic',
                label: _pick(
                  l,
                  'I need NIC guidance',
                  'NIC පිළිබඳ මඟපෙන්වීමක් අවශ්‍යයි',
                  'NIC தொடர்பான வழிகாட்டுதல் தேவை',
                ),
              ),
            ],
          ),
        ],
      ),
      LifeEventModel(
        eventId: 'retirement',
        category: LifeEventCategory.socialWelfare,
        title: _pick(l, 'Retirement', 'විශ්‍රාම ගැනීම', 'ஓய்வு பெறுதல்'),
        description: _pick(
          l,
          'Explore civil service retirement pension guidance and responsible department steps.',
          'විශ්‍රාම වැටුප් මඟපෙන්වීම සහ අදාළ දෙපාර්තමේන්තු පියවර පරීක්ෂා කරන්න.',
          'ஓய்வூதிய வழிகாட்டல் மற்றும் சம்பந்தப்பட்ட திணைக்களப் படிகளைப் பாருங்கள்.',
        ),
        recommendedServiceIds: const ['srv_senior_pension'],
        selectedLanguage: l,
        fallbackApplied: false,
        clarificationQuestions: [
          LifeEventClarificationQuestion(
            questionId: 'pension_stage',
            prompt: _pick(
              l,
              'What support do you need right now?',
              'දැනට ඔබට අවශ්‍ය සහාය කුමක්ද?',
              'தற்போது உங்களுக்கு எந்த உதவி தேவை?',
            ),
            options: [
              LifeEventQuestionOption(
                optionId: 'new_claim',
                label: _pick(
                  l,
                  'New pension setup',
                  'නව ලියාපදිංචිය',
                  'புதிய பதிவு',
                ),
              ),
              LifeEventQuestionOption(
                optionId: 'life_cert',
                label: _pick(
                  l,
                  'Annual confirmation',
                  'වාර්ෂික තහවුරු කිරීම',
                  'வருடாந்த உறுதிப்படுத்தல்',
                ),
              ),
            ],
          ),
        ],
      ),
    ];
  }

  List<LifeNavigatorRecommendedService> _recommendationsForEvent(
    String eventId,
    String l,
    Map<String, String> clarifications,
  ) {
    switch (eventId) {
      case 'new_birth':
        final isHome = clarifications['birth_place'] == 'home';
        return [
          LifeNavigatorRecommendedService(
            serviceId: 'srv_birth_certificate_copy',
            title: _pick(
              l,
              'Issuance of Certified Copy of Birth Certificate',
              'උප්පැන්න සහතිකයේ සහතික කළ පිටපතක් ලබා ගැනීම',
              'பிறப்புச் சான்றிதழின் சான்றளிக்கப்பட்ட பிரதியைப் பெறுதல்',
            ),
            description: _pick(
              l,
              'Request a certified copy of an already registered birth certificate via e-BMD or a Divisional Secretariat.',
              'ලියාපදිංචි කළ උප්පැන්න සහතිකයක සහතික කළ පිටපතක් e-BMD හෝ ප්‍රාදේශීය ලේකම් කාර්යාලය හරහා ඉල්ලුම් කරන්න.',
              'பதிவு செய்யப்பட்ட பிறப்புச் சான்றிதழின் சான்றளிக்கப்பட்ட பிரதியை e-BMD அல்லது பிரதேச செயலகம் வழியாகக் கோருங்கள்.',
            ),
            departmentId: 'dept_registrar_general',
            departmentName: _pick(
              l,
              "Registrar General's Department",
              'රෙජිස්ට්‍රාර් ජනරාල් දෙපාර්තමේන්තුව',
              'பதிவாளர் நாயகம் திணைக்களம்',
            ),
            verificationStatus: 'verified_official',
            isDemo: true,
            requiredDocumentIds: const <String>[],
            applicationStepCount: 4,
            whyRelevant: isHome
                ? _pick(
                    l,
                    'Recommended first: Check whether the birth record is already registered with the Divisional Secretariat before requesting copies.',
                    'පළමුව නිර්දේශිතයි: පිටපත් ඉල්ලීමට පෙර ප්‍රාදේශීය ලේකම් කාර්යාලයේ උපත ලියාපදිංචි වී ඇත්දැයි තහවුරු කරන්න.',
                    'முதலில் பரிந்துரைக்கப்படுகிறது: நகல்களைக் கோருவதற்கு முன் பிரதேச செயலகத்தில் பிறப்பு பதிவு செய்யப்பட்டுள்ளதா என்பதை உறுதிப்படுத்தவும்.',
                  )
                : _pick(
                    l,
                    'Recommended first: Check record availability in e-BMD or through the registration Divisional Secretariat.',
                    'පළමුව නිර්දේශිතයි: e-BMD පද්ධතියේ හෝ අදාළ ප්‍රාදේශීය ලේකම් කාර්යාලයේ වාර්තා ඇත්දැයි පරීක්ෂා කරන්න.',
                    'முதலில் பரிந்துரைக்கப்படுகிறது: e-BMD அல்லது பதிவு செய்யப்பட்ட பிரதேச செயலகத்தில் பதிவு உள்ளதா எனச் சரிபார்க்கவும்.',
                  ),
            nextActions: [
              _pick(
                l,
                'Check e-BMD availability or contact the registration Divisional Secretariat.',
                'e-BMD හි වාර්තා ඇත්දැයි පරීක්ෂා කරන්න හෝ ප්‍රාදේශීය ලේකම් කාර්යාලය අමතන්න.',
                'e-BMD-இல் பதிவு உள்ளதா எனச் சரிபார்க்கவும் அல்லது பிரதேச செயலகத்தைத் தொடர்பு கொள்ளவும்.',
              ),
              _pick(
                l,
                'Open the service guide to review fees and certified copy steps.',
                'ගාස්තු සහ පියවර බැලීමට සේවා විස්තර පිටුව විවෘත කරන්න.',
                'கட்டணங்கள் மற்றும் படிகளைப் பார்க்க சேவை வழிகாட்டியைத் திறக்கவும்.',
              ),
            ],
          ),
        ];

      case 'international_travel':
        final needsNic =
            clarifications['travel_passport_status'] == 'needs_nic';
        final passport = LifeNavigatorRecommendedService(
          serviceId: 'srv_passport_ordinary',
          title: _pick(
            l,
            'Ordinary Passport Application',
            'සාමාන්‍ය විදේශ ගමන් බලපත්‍රය',
            'சாதாரண கடவுச்சீட்டு விண்ணப்பம்',
          ),
          description: _pick(
            l,
            'Apply for or renew an ordinary Sri Lankan passport for overseas travel.',
            'විදේශ ගමන් සඳහා සාමාන්‍ය ශ්‍රී ලංකා විදේශ ගමන් බලපත්‍රය අයදුම් කිරීම හෝ අලුත් කිරීම.',
            'வெளிநாட்டுப் பயணத்திற்கு சாதாரண இலங்கை கடவுச்சீட்டுக்கு விண்ணப்பிக்கவும் அல்லது புதுப்பிக்கவும்.',
          ),
          departmentId: 'dept_immigration',
          departmentName: _pick(
            l,
            'Department of Immigration & Emigration',
            'ආගමන හා විගමන දෙපාර්තමේන්තුව',
            'குடிவரவு மற்றும் குடியகல்வுத் திணைக்களம்',
          ),
          verificationStatus: 'verified_official',
          isDemo: true,
          requiredDocumentIds: const [
            'doc_nic',
            'doc_birth_cert',
            'doc_photo_receipt',
          ],
          applicationStepCount: 4,
          whyRelevant: _pick(
            l,
            'Core requirement for international travel (normal or urgent one-day service).',
            'අන්තර්ජාතික ගමන් සඳහා ප්‍රධාන අවශ්‍යතාවය (සාමාන්‍ය හෝ එක්දින හදිසි සේවාව).',
            'சர்வதேச பயணத்திற்கான முக்கியத் தேவை (வழமையான அல்லது ஒரு நாள் அவசர சேவை).',
          ),
          requiredDocuments: [
            LifeNavigatorDocumentItem(
              documentId: 'doc_nic',
              name: _pick(
                l,
                'National Identity Card (Original and clear copy)',
                'ජාතික හැඳුනුම්පත (මුල් පිටපත සහ පැහැදිලි පිටපත)',
                'தேசிய அடையாள அட்டை (மூலமும் தெளிவான பிரதியும்)',
              ),
            ),
            LifeNavigatorDocumentItem(
              documentId: 'doc_birth_cert',
              name: _pick(
                l,
                'Original Birth Certificate',
                'මුල් උප්පැන්න සහතිකය',
                'மூல பிறப்புச் சான்றிதழ்',
              ),
            ),
            LifeNavigatorDocumentItem(
              documentId: 'doc_photo_receipt',
              name: _pick(
                l,
                'Digital Studio Photograph Acknowledgement Receipt',
                'ඩිජිටල් ඡායාරූප ලැබීම් පිළිගැනීමේ රිසිට්පත',
                'டிஜிட்டல் புகைப்பட ஒப்புதல் ரசீது',
              ),
            ),
          ],
          nextActions: [
            _pick(
              l,
              'Obtain an authorized studio digital photograph acknowledgement receipt.',
              'අනුමත ඡායාරූප ශාලාවකින් ඩිජිටල් ඡායාරූප රිසිට්පත ලබාගන්න.',
              'அங்கீகரிக்கப்பட்ட நிலையத்திலிருந்து டிஜிட்டல் புகைப்பட ஒப்புதல் ரசீதைப் பெறவும்.',
            ),
            _pick(
              l,
              'Check submission channels and fees in the service detail guide.',
              'සේවා විස්තර පිටුවෙන් අයදුම් කිරීමේ ක්‍රම සහ ගාස්තු පරීක්ෂා කරන්න.',
              'சேவை வழிகாட்டியில் சமர்ப்பிப்பு முறைகள் மற்றும் கட்டணங்களைப் பார்க்கவும்.',
            ),
          ],
        );

        final nic = LifeNavigatorRecommendedService(
          serviceId: 'srv_nic_application',
          title: _pick(
            l,
            'National Identity Card (NIC) Application',
            'ජාතික හැඳුනුම්පත් (NIC) අයදුම් කිරීම',
            'தேசிய அடையாள அட்டை (NIC) விண்ணப்பம்',
          ),
          description: _pick(
            l,
            'Prototype guide for first-time or replacement NIC requests; confirm exact documents and fees with the Department for Registration of Persons.',
            'මුල් හෝ ආදේශක NIC ඉල්ලීම් සඳහා ආදර්ශ මඟපෙන්වීම; වත්මන් ලේඛන සහ ගාස්තු පුද්ගලයන් ලියාපදිංචි කිරීමේ දෙපාර්තමේන්තුවෙන් තහවුරු කරන්න.',
            'முதல் முறை அல்லது மாற்று NIC கோரிக்கைகளுக்கான மாதிரி வழிகாட்டி; ஆவணங்கள் மற்றும் கட்டணங்களை ஆட்பதிவுத் திணைக்களத்தில் உறுதிப்படுத்தவும்.',
          ),
          departmentId: 'dept_registration_of_persons',
          departmentName: _pick(
            l,
            'Department for Registration of Persons',
            'පුද්ගලයන් ලියාපදිංචි කිරීමේ දෙපාර්තමේන්තුව',
            'ஆட்பதிவுத் திணைக்களம்',
          ),
          verificationStatus: 'unverified',
          isDemo: true,
          requiredDocumentIds: const <String>[],
          applicationStepCount: 4,
          whyRelevant: needsNic
              ? _pick(
                  l,
                  'If you need to apply for or replace an NIC, confirm the current process with the Department for Registration of Persons before choosing your next step.',
                  'NIC එකක් සඳහා අයදුම් කිරීමට හෝ එය ප්‍රතිස්ථාපනය කිරීමට අවශ්‍ය නම්, ඊළඟ පියවර තෝරා ගැනීමට පෙර පුද්ගලයන් ලියාපදිංචි කිරීමේ දෙපාර්තමේන්තුවෙන් වත්මන් ක්‍රියාවලිය තහවුරු කරන්න.',
                  'NIC-க்கு விண்ணப்பிக்க அல்லது மாற்ற வேண்டியிருந்தால், அடுத்த படியைத் தீர்மானிக்கும் முன் ஆட்பதிவுத் திணைக்களத்தில் தற்போதைய நடைமுறையை உறுதிப்படுத்தவும்.',
                )
              : _pick(
                  l,
                  'This may help if your NIC is damaged or its details need updating; confirm current requirements with the department.',
                  'ඔබේ වත්මන් හැඳුනුම්පත හානි වී ඇත්නම් හෝ යාවත්කාලීන කිරීමට අවශ්‍ය නම් ප්‍රයෝජනවත් වේ.',
                  'உங்கள் NIC சேதமடைந்திருந்தால் அல்லது விவரங்களைப் புதுப்பிக்க வேண்டியிருந்தால் இது உதவலாம்; தற்போதைய தேவைகளைத் திணைக்களத்தில் உறுதிப்படுத்தவும்.',
                ),
          nextActions: [
            _pick(
              l,
              'Confirm current application forms and required documents with the Department for Registration of Persons.',
              'පුද්ගලයන් ලියාපදිංචි කිරීමේ දෙපාර්තමේන්තුවෙන් වත්මන් අයදුම්පත් සහ අවශ්‍ය ලේඛන තහවුරු කරන්න.',
              'ஆட்பதிவுத் திணைக்களத்தில் தற்போதைய விண்ணப்பப் படிவங்கள் மற்றும் ஆவணங்களை உறுதிப்படுத்தவும்.',
            ),
          ],
        );

        return needsNic ? [nic, passport] : [passport, nic];

      case 'retirement':
        final isLifeCert = clarifications['pension_stage'] == 'life_cert';
        return [
          LifeNavigatorRecommendedService(
            serviceId: 'srv_senior_pension',
            title: _pick(
              l,
              'Civil Service Retirement Pension Application',
              'රාජ්‍ය සේවා විශ්‍රාම වැටුප් අයදුම්පත',
              'அரச சேவை ஓய்வூதிய விண்ணப்பம்',
            ),
            description: _pick(
              l,
              'Prototype entry for public-sector retirement pension guidance. Confirm current eligibility, documents, and timelines with the Department of Pensions.',
              'රාජ්‍ය සේවා විශ්‍රාම වැටුප් මඟපෙන්වීම සඳහා මූලාකෘති තොරතුරු. වත්මන් සුදුසුකම් සහ ලේඛන විශ්‍රාම වැටුප් දෙපාර්තමේන්තුවෙන් තහවුරු කරන්න.',
              'அரச சேவை ஓய்வூதியம் குறித்த முன்மாதிரி தகவல். தற்போதைய தகுதி மற்றும் ஆவணங்களை ஓய்வூதியத் திணைக்களத்தில் உறுதிப்படுத்தவும்.',
            ),
            departmentId: 'dept_pensions',
            departmentName: _pick(
              l,
              'Department of Pensions',
              'විශ්‍රාම වැටුප් දෙපාර්තමේන්තුව',
              'ஓய்வூதியத் திணைக்களம்',
            ),
            verificationStatus: 'unverified',
            isDemo: true,
            requiredDocumentIds: const <String>[],
            applicationStepCount: 4,
            whyRelevant: isLifeCert
                ? _pick(
                    l,
                    'Confirm annual pensioner verification requirements directly with the Department of Pensions.',
                    'වාර්ෂික විශ්‍රාමික තහවුරු කිරීමේ අවශ්‍යතා විශ්‍රාම වැටුප් දෙපාර්තමේන්තුවෙන් සෘජුවම තහවුරු කරන්න.',
                    'வருடாந்த ஓய்வூதியர் உறுதிப்படுத்தல் தேவைகளை ஓய்வூதியத் திணைக்களத்திடம் நேரடியாக உறுதிப்படுத்தவும்.',
                  )
                : _pick(
                    l,
                    'Primary guide for initiating civil service pension inquiries with the Department of Pensions and your employing authority.',
                    'විශ්‍රාම වැටුප් දෙපාර්තමේන්තුව සහ ඔබේ සේවායෝජක ආයතනය සමඟ විමසීම් ආරම්භ කිරීමට ප්‍රධාන මඟපෙන්වීම.',
                    'ஓய்வூதியத் திணைக்களம் மற்றும் பணியமர்த்தும் அதிகாரியுடன் விசாரணைகளைத் தொடங்குவதற்கான முதன்மை வழிகாட்டி.',
                  ),
            nextActions: [
              _pick(
                l,
                'Contact the Department of Pensions and your employing authority to confirm scheme rules and checklists.',
                'ක්‍රමවේද සහ ලේඛන ලැයිස්තුව තහවුරු කිරීමට විශ්‍රාම වැටුප් දෙපාර්තමේන්තුව සහ සේවායෝජක ආයතනය අමතන්න.',
                'திட்ட விதிகள் மற்றும் ஆவணப் பட்டியலை உறுதிப்படுத்த ஓய்வூதியத் திணைக்களம் மற்றும் பணியமர்த்தும் அதிகாரியைத் தொடர்பு கொள்ளவும்.',
              ),
              _pick(
                l,
                'Review the full service detail page before starting an inquiry.',
                'විමසීමක් ආරම්භ කිරීමට පෙර සම්පූර්ණ සේවා විස්තර පිටුව බලන්න.',
                'விசாரணையைத் தொடங்குவதற்கு முன் முழு சேவை விவரப் பக்கத்தைப் பார்க்கவும்.',
              ),
            ],
          ),
        ];

      default:
        return const <LifeNavigatorRecommendedService>[];
    }
  }
}

final lifeNavigatorRepositoryProvider =
    Provider<LifeNavigatorRepository>((ref) {
  final config = ref.watch(appConfigProvider);
  if (config.useLiveLifeNavigatorApi) {
    return ApiLifeNavigatorRepository(ref.watch(apiClientProvider));
  }
  return const MockLifeNavigatorRepository();
});
