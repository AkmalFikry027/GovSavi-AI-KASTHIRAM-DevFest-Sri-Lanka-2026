import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/core/privacy/sensitive_input_guard.dart';
import 'package:govsavi_mobile/features/assistant/assistant_models.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

/// Repository contract for GovAI grounded Q&A.
abstract interface class AssistantRepository {
  bool get isLiveBackend;

  Future<AssistantAnswer> askQuestion({
    required String question,
    required String preferredLanguage,
    String? serviceId,
  });
}

/// Client-side privacy preflight. The backend must enforce its own policy;
/// this guard prevents obvious sensitive values from leaving the device.
abstract final class AssistantInputPrivacyGuard {
  static final RegExp _email = RegExp(
    r'\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b',
    caseSensitive: false,
  );
  static final RegExp _phone = RegExp(
    r'(?<!\d)(?:\+94|0094|0)?\s*7\d(?:[\s().-]*\d){7}(?!\d)',
  );
  static final RegExp _identifier = RegExp(
    r'\b(?:\d{9}[vVxX]|\d{12}|[A-Z]\d{7})\b',
    caseSensitive: false,
  );
  static final RegExp _credential = RegExp(
    r'\b(?:bearer\s+\S{12,}|(?:api[_ -]?key|access[_ -]?token|refresh[_ -]?token|password|passwd|secret)\s*(?:is\s+|[:=]\s*)\S+|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)\b',
    caseSensitive: false,
  );
  static final RegExp _sensitiveKeyword = RegExp(
    r'\b(?:passcode|pin|otp|cvv)\b',
    caseSensitive: false,
  );
  static final RegExp _sensitiveContext = RegExp(
    r'\b(?:my\s+)?(?:nic|national\s+identity\s+card|passport|bank\s+account|account\s+number|identity\s+document|login\s+details|medical\s+record)\b.{0,40}\b(?:is|:|number|no\.?|says|shows|contains|reads)\b',
    caseSensitive: false,
  );

  static bool containsSensitiveInput(String value) {
    return SensitiveInputGuard.containsSensitiveInput(value) ||
        _email.hasMatch(value) ||
        _phone.hasMatch(value) ||
        _identifier.hasMatch(value) ||
        _credential.hasMatch(value) ||
        _sensitiveKeyword.hasMatch(value) ||
        _sensitiveContext.hasMatch(value);
  }

  static AssistantAnswer? refusalFor(String question, String language) {
    if (!containsSensitiveInput(question)) return null;
    final normalizedLanguage = switch (language.toLowerCase()) {
      'si' => 'si',
      'ta' => 'ta',
      _ => 'en',
    };
    final answer = switch (normalizedLanguage) {
      'si' =>
        'පෞද්ගලිකත්වය ආරක්ෂා කිරීම සඳහා NIC, ගමන් බලපත්‍ර, දුරකථන, විද්‍යුත් තැපැල්, ගිණුම් හෝ රහස්‍ය තොරතුරු මෙහි ඇතුළත් නොකරන්න. සාමාන්‍ය සේවා ප්‍රශ්නයක් පමණක් අසන්න.',
      'ta' =>
        'உங்கள் தனியுரிமையைப் பாதுகாக்க NIC, கடவுச்சீட்டு, தொலைபேசி, மின்னஞ்சல், கணக்கு அல்லது ரகசிய விவரங்களை இங்கே உள்ளிட வேண்டாம். பொதுவான சேவை கேள்வியை மட்டும் கேளுங்கள்.',
      _ =>
        'To protect your privacy, do not enter NIC, passport, phone, email, account, or secret details here. Ask only a general service question.',
    };
    final limitation = switch (normalizedLanguage) {
      'si' => 'පෞද්ගලිකත්වය ආරක්ෂා කිරීමට මෙම තොරතුරු උපාංගයෙන් යවා නැත.',
      'ta' => 'தனியுரிமையைப் பாதுகாக்க இந்தத் தகவல் சாதனத்திலிருந்து அனுப்பப்படவில்லை.',
      _ => 'This information was not sent from this device to protect privacy.',
    };
    return AssistantAnswer(
      answer: answer,
      language: normalizedLanguage,
      status: AssistantAnswerStatus.sensitiveInputRejected,
      limitations: [limitation],
      isDemonstration: true,
    );
  }
}

/// API-backed GovAI repository aligned with `POST /api/v1/assistant/answers`.
///
/// Activated only when `USE_LIVE_ASSISTANT_API=true` (once backend assistant
/// endpoint is merged and running). Never sends client-side roles or IDs.
class ApiAssistantRepository implements AssistantRepository {
  const ApiAssistantRepository(
    this._client, {
    required bool isAuthenticated,
  }) : _isAuthenticated = isAuthenticated;

  final GovSaviApiClient _client;
  final bool _isAuthenticated;

  @override
  bool get isLiveBackend => true;

  @override
  Future<AssistantAnswer> askQuestion({
    required String question,
    required String preferredLanguage,
    String? serviceId,
  }) async {
    final refusal = AssistantInputPrivacyGuard.refusalFor(
      question,
      preferredLanguage,
    );
    if (refusal != null) return refusal;
    final body = <String, dynamic>{
      'question': question.trim(),
      'preferred_language': preferredLanguage,
      if (serviceId != null && serviceId.isNotEmpty) 'service_id': serviceId,
    };
    final json = await _client.postJson(
      '/assistant/answers',
      body: body,
      authenticated: _isAuthenticated,
    );
    final answer = AssistantAnswer.fromJson(json);
    if (answer.language != preferredLanguage) {
      throw const AppException(
        code: ApiErrorCode.httpError,
        message: 'The server returned an invalid assistant response.',
      );
    }
    return answer;
  }
}

/// Isolated local simulated repository for frontend development before
/// `POST /api/v1/assistant/answers` is released on `origin/dev`.
///
/// Every answer is explicitly marked `syntheticDemonstration` and
/// `isDemonstration: true` with clear non-authoritative disclaimers.
class MockAssistantRepository implements AssistantRepository {
  const MockAssistantRepository({
    this.simulatedDelay = const Duration(milliseconds: 250),
  });

  final Duration simulatedDelay;

  @override
  bool get isLiveBackend => false;

  @override
  Future<AssistantAnswer> askQuestion({
    required String question,
    required String preferredLanguage,
    String? serviceId,
  }) async {
    if (simulatedDelay > Duration.zero) {
      await Future<void>.delayed(simulatedDelay);
    }

    final trimmed = question.trim();
    final lang = _normalizeLanguage(preferredLanguage);

    final refusal = AssistantInputPrivacyGuard.refusalFor(trimmed, lang);
    if (refusal != null) return refusal;

    final lower = trimmed.toLowerCase();
    final matchedId = serviceId ?? _detectServiceId(lower, trimmed);

    switch (matchedId) {
      case 'srv_birth_certificate_copy':
        return _birthCertificateAnswer(lang);
      case 'srv_passport_ordinary':
        return _passportAnswer(lang);
      case 'srv_senior_pension':
        return _pensionAnswer(lang);
      case 'srv_tin_registration':
        return _tinAnswer(lang);
      default:
        return _fallbackAnswer(lang);
    }
  }

  String _normalizeLanguage(String code) {
    switch (code.toLowerCase()) {
      case 'si':
        return 'si';
      case 'ta':
        return 'ta';
      default:
        return 'en';
    }
  }

  String? _detectServiceId(String lower, String raw) {
    if (lower.contains('birth certificate') ||
        lower.contains('birth cert') ||
        lower.contains('certificate copy') ||
        raw.contains('උප්පැන්න සහතික') ||
        raw.contains('பிறப்புச் சான்றிதழ்')) {
      return 'srv_birth_certificate_copy';
    }
    if (lower.contains('passport') ||
        raw.contains('ගමන් බලපත්‍ර') ||
        raw.contains('கடவுச்சீட்டு')) {
      return 'srv_passport_ordinary';
    }
    if (RegExp(r'\bpension\b').hasMatch(lower) ||
        raw.contains('විශ්‍රාම වැටුප්') ||
        raw.contains('ஓய்வூதியம்')) {
      return 'srv_senior_pension';
    }
    if (RegExp(r'\btin\b').hasMatch(lower) ||
        lower.contains('tax identification') ||
        lower.contains('taxpayer identification') ||
        lower.contains('inland revenue') ||
        raw.contains('බදු හඳුනාගැනීමේ අංකය') ||
        raw.contains('வரி அடையாள எண்')) {
      return 'srv_tin_registration';
    }
    return null;
  }

  AssistantAnswer _birthCertificateAnswer(String lang) {
    final answer = switch (lang) {
      'si' =>
        'උප්පැන්න සහතික පිටපතක් ලබා ගැනීමට:\n'
            '1. උපන් දිනය, උපන් ස්ථානය සහ දෙමව්පියන්ගේ විස්තර සූදානම් කරගන්න.\n'
            '2. අදාළ ප්‍රාදේශීය ලේකම් කාර්යාලය හෝ රෙජිස්ට්‍රාර් ජනරාල් දෙපාර්තමේන්තුව හරහා ඉල්ලුම් කරන්න.\n'
            '3. අයදුම්කරුගේ හැඳුනුම්පත රැගෙන යන්න.',
      'ta' =>
        'பிறப்புச் சான்றிதழ் நகலைப் பெற:\n'
            '1. பிறந்த தேதி, பிறந்த இடம் மற்றும் பெற்றோர் விவரங்களைத் தயாராக வைத்திருக்கவும்.\n'
            '2. சம்பந்தப்பட்ட பிரதேச செயலகம் அல்லது பதிவாளர் நாயகம் திணைக்களத்தில் விண்ணப்பிக்கவும்.\n'
            '3. விண்ணப்பதாரரின் அடையாள அட்டையைக் கொண்டு செல்லவும்.',
      _ =>
        'To request a certified Birth Certificate copy:\n'
            '1. Gather the date of birth, place of birth, and parents’ full names.\n'
            '2. Apply through the relevant Divisional Secretariat or Registrar General’s Department.\n'
            '3. Bring the applicant’s valid identification.',
    };
    return AssistantAnswer(
      answer: answer,
      language: lang,
      status: AssistantAnswerStatus.syntheticDemonstration,
      citations: [
        AssistantCitation(
          citationId: 'cit-birth-demo-1',
          segmentId: 'seg_birth_01',
          knowledgeId: 'k_birth_certificate_copy',
          contentVersion: 1,
          sourceId: 'src_rgd_demo',
          sourceTitle: switch (lang) {
            'si' => 'රෙජිස්ට්‍රාර් ජනරාල් දෙපාර්තමේන්තුව (ආදර්ශ මඟපෙන්වීම)',
            'ta' => 'பதிவாளர் நாயகம் திணைக்களம் (மாதிரி வழிகாட்டி)',
            _ => "Registrar General's Department (Simulated Guide)",
          },
          sourceUrl: 'https://www.rgd.gov.lk',
          verificationDate: '2026-12-08',
          contentLanguage: lang,
          requestedLanguage: lang,
          languageFallback: false,
          classification: 'synthetic_demo',
          isSyntheticDemo: true,
        ),
      ],
      limitations: [
        _demoDisclaimer(lang),
      ],
      isDemonstration: true,
      suggestedServiceId: 'srv_birth_certificate_copy',
      suggestedServiceTitle: switch (lang) {
        'si' => 'උප්පැන්න සහතික පිටපත',
        'ta' => 'பிறப்புச் சான்றிதழ் நகல்',
        _ => 'Birth Certificate Copy',
      },
      suggestedDepartment: switch (lang) {
        'si' => 'රෙජිස්ට්‍රාර් ජනරාල් දෙපාර්තමේන්තුව',
        'ta' => 'பதிவாளர் நாயகம் திணைக்களம்',
        _ => "Registrar General's Department",
      },
      isFreeService: false,
    );
  }

  AssistantAnswer _passportAnswer(String lang) {
    final answer = switch (lang) {
      'si' =>
        'ශ්‍රී ලංකා විදේශ ගමන් බලපත්‍රයක් අයදුම් කිරීමට හෝ අලුත් කිරීමට:\n'
            '1. මුල් උප්පැන්න සහතිකය සහ ජාතික හැඳුනුම්පත (NIC) සූදානම් කරගන්න.\n'
            '2. අනුමත ඡායාරූප ශාලාවකින් ඩිජිටල් ඡායාරූප රිසිට්පත ලබාගන්න.\n'
            '3. ආගමන හා විගමන දෙපාර්තමේන්තුවේ දිනයක් වෙන්කරගෙන K-35A අයදුම්පත භාර දෙන්න.',
      'ta' =>
        'இலங்கை கடவுச்சீட்டு விண்ணப்பிக்க அல்லது புதுப்பிக்க:\n'
            '1. அசல் பிறப்புச் சான்றிதழ் மற்றும் தேசிய அடையாள அட்டையை (NIC) தயார் செய்யவும்.\n'
            '2. அங்கீகரிக்கப்பட்ட புகைப்பட நிலையத்தில் டிஜிட்டல் புகைப்பட ரசீதைப் பெறவும்.\n'
            '3. குடிவரவு மற்றும் குடியகல்வுத் திணைக்களத்தில் நேரம் முன்பதிவு செய்து K-35A படிவத்தை சமர்ப்பிக்கவும்.',
      _ =>
        'To apply for or renew an ordinary Sri Lankan passport:\n'
            '1. Prepare your original Birth Certificate and National Identity Card (NIC).\n'
            '2. Obtain an authorized digital studio photo receipt.\n'
            '3. Book an appointment with the Department of Immigration & Emigration and submit Form K-35A.',
    };
    return AssistantAnswer(
      answer: answer,
      language: lang,
      status: AssistantAnswerStatus.syntheticDemonstration,
      citations: [
        AssistantCitation(
          citationId: 'cit-passport-demo-1',
          segmentId: 'seg_passport_01',
          knowledgeId: 'k_passport_ordinary',
          contentVersion: 1,
          sourceId: 'src_immigration_demo',
          sourceTitle: switch (lang) {
            'si' => 'ආගමන හා විගමන දෙපාර්තමේන්තුව (ආදර්ශ මඟපෙන්වීම)',
            'ta' => 'குடிவரவு மற்றும் குடியகல்வுத் திணைக்களம் (மாதிரி வழிகாட்டி)',
            _ => 'Department of Immigration & Emigration (Simulated Guide)',
          },
          sourceUrl: 'https://www.immigration.gov.lk',
          verificationDate: '2026-12-08',
          contentLanguage: lang,
          requestedLanguage: lang,
          languageFallback: false,
          classification: 'synthetic_demo',
          isSyntheticDemo: true,
        ),
      ],
      limitations: [_demoDisclaimer(lang)],
      isDemonstration: true,
      suggestedServiceId: 'srv_passport_ordinary',
      suggestedServiceTitle: switch (lang) {
        'si' => 'සාමාන්‍ය විදේශ ගමන් බලපත්‍රය',
        'ta' => 'சாதாரண கடவுச்சீட்டு',
        _ => 'Ordinary Passport Application',
      },
      suggestedDepartment: switch (lang) {
        'si' => 'ආගමන හා විගමන දෙපාර්තමේන්තුව',
        'ta' => 'குடிவரவு மற்றும் குடியகல்வுத் திணைக்களம்',
        _ => 'Department of Immigration & Emigration',
      },
      isFreeService: false,
    );
  }

  AssistantAnswer _pensionAnswer(String lang) {
    final answer = switch (lang) {
      'si' =>
        'විශ්‍රාම වැටුප් ලියාපදිංචිය හෝ සහාය සඳහා:\n'
            '1. ජාතික හැඳුනුම්පත, විශ්‍රාම ලිපිය සහ බැංකු ගිණුම් විස්තර සූදානම් කරගන්න.\n'
            '2. ඔබේ ප්‍රාදේශීය ලේකම් කාර්යාලයේ විශ්‍රාම වැටුප් අංශය හෝ විශ්‍රාම වැටුප් දෙපාර්තමේන්තුව අමතන්න.\n'
            '3. ජීවන සහතික වාර්ෂිකව යාවත්කාලීන කිරීමට අමතක නොකරන්න.',
      'ta' =>
        'ஓய்வூதியப் பதிவு அல்லது உதவிக்கு:\n'
            '1. தேசிய அடையாள அட்டை, ஓய்வுக் கடிதம் மற்றும் வங்கிக் கணக்கு விவரங்களைத் தயாராக வைத்திருக்கவும்.\n'
            '2. உங்கள் பிரதேச செயலக ஓய்வூதியப் பிரிவு அல்லது ஓய்வூதியத் திணைக்களத்தைத் தொடர்பு கொள்ளவும்.\n'
            '3. வருடாந்த உயிர்ச் சான்றிதழைப் புதுப்பிக்க நினைவில் கொள்ளவும்.',
      _ =>
        'For senior citizen pension registration and support:\n'
            '1. Prepare your NIC, retirement/eligibility letter, and bank account details.\n'
            '2. Contact the Pensions branch at your Divisional Secretariat or the Department of Pensions.\n'
            '3. Complete annual life-certificate confirmation when requested.',
    };
    return AssistantAnswer(
      answer: answer,
      language: lang,
      status: AssistantAnswerStatus.syntheticDemonstration,
      citations: [
        AssistantCitation(
          citationId: 'cit-pension-demo-1',
          segmentId: 'seg_pension_01',
          knowledgeId: 'k_senior_pension',
          contentVersion: 1,
          sourceId: 'src_pensions_demo',
          sourceTitle: switch (lang) {
            'si' => 'විශ්‍රාම වැටුප් දෙපාර්තමේන්තුව (ආදර්ශ මඟපෙන්වීම)',
            'ta' => 'ஓய்வூதியத் திணைக்களம் (மாதிரி வழிகாட்டி)',
            _ => 'Department of Pensions (Simulated Guide)',
          },
          sourceUrl: 'https://www.pensions.gov.lk',
          verificationDate: '2026-12-08',
          contentLanguage: lang,
          requestedLanguage: lang,
          languageFallback: false,
          classification: 'synthetic_demo',
          isSyntheticDemo: true,
        ),
      ],
      limitations: [_demoDisclaimer(lang)],
      isDemonstration: true,
      suggestedServiceId: 'srv_senior_pension',
      suggestedServiceTitle: switch (lang) {
        'si' => 'විශ්‍රාම වැටුප් සේවා',
        'ta' => 'மூத்த குடிமக்கள் ஓய்வூதியம்',
        _ => 'Senior Pension Services',
      },
      suggestedDepartment: switch (lang) {
        'si' => 'විශ්‍රාම වැටුප් දෙපාර්තමේන්තුව',
        'ta' => 'ஓய்வூதியத் திணைக்களம்',
        _ => 'Department of Pensions',
      },
      isFreeService: true,
    );
  }

  AssistantAnswer _tinAnswer(String lang) {
    final answer = switch (lang) {
      'si' =>
        'බදු හඳුනාගැනීමේ අංකය (TIN) සඳහා ලියාපදිංචි වීමට:\n'
            '1. ජාතික හැඳුනුම්පත (NIC) සහ පදිංචි ලිපිනය තහවුරු කරන ලේඛනයක් සූදානම් කරගන්න.\n'
            '2. දේශීය ආදායම් දෙපාර්තමේන්තුවේ (IRD) e-Services හරහා හෝ ප්‍රාදේශීය කාර්යාලයේදී අයදුම් කරන්න.\n'
            '3. පුද්ගලික TIN ලියාපදිංචිය නොමිලේ සිදු කෙරේ.',
      'ta' =>
        'வரி அடையாள எண் (TIN) பதிவு செய்ய:\n'
            '1. தேசிய அடையாள அட்டை (NIC) மற்றும் முகவரிச் சான்றைத் தயார் செய்யவும்.\n'
            '2. உள்நாட்டு இறைவரித் திணைக்களத்தின் (IRD) e-Services அல்லது பிராந்திய அலுவலகம் வழியாக விண்ணப்பிக்கவும்.\n'
            '3. தனிநபர் TIN பதிவு இலவசமானது.',
      _ =>
        'To register for a Taxpayer Identification Number (TIN):\n'
            '1. Prepare your National Identity Card (NIC) and proof of residential address.\n'
            '2. Apply online via the Inland Revenue Department (IRD) e-Services portal or at a regional office.\n'
            '3. Individual TIN registration is free of charge.',
    };
    return AssistantAnswer(
      answer: answer,
      language: lang,
      status: AssistantAnswerStatus.syntheticDemonstration,
      citations: [
        AssistantCitation(
          citationId: 'cit-tin-demo-1',
          segmentId: 'seg_tin_01',
          knowledgeId: 'k_tin_registration',
          contentVersion: 1,
          sourceId: 'src_ird_demo',
          sourceTitle: switch (lang) {
            'si' => 'දේශීය ආදායම් දෙපාර්තමේන්තුව (ආදර්ශ මඟපෙන්වීම)',
            'ta' => 'உள்நாட்டு இறைவரித் திணைக்களம் (மாதிரி வழிகாட்டி)',
            _ => 'Inland Revenue Department (Simulated Guide)',
          },
          sourceUrl: 'https://www.ird.gov.lk',
          verificationDate: '2026-12-08',
          contentLanguage: lang,
          requestedLanguage: lang,
          languageFallback: false,
          classification: 'synthetic_demo',
          isSyntheticDemo: true,
        ),
      ],
      limitations: [_demoDisclaimer(lang)],
      isDemonstration: true,
      suggestedServiceId: 'srv_tin_registration',
      suggestedServiceTitle: switch (lang) {
        'si' => 'TIN බදු ලියාපදිංචිය',
        'ta' => 'TIN வரிப் பதிவு',
        _ => 'TIN Registration',
      },
      suggestedDepartment: switch (lang) {
        'si' => 'දේශීය ආදායම් දෙපාර්තමේන්තුව',
        'ta' => 'உள்நாட்டு இறைவரித் திணைக்களம்',
        _ => 'Inland Revenue Department',
      },
      isFreeService: true,
    );
  }

  AssistantAnswer _fallbackAnswer(String lang) {
    final answer = switch (lang) {
      'si' =>
        'මෙම විෂය පිළිබඳ තහවුරු කළ මඟපෙන්වීමක් දැනට නොමැත. කරුණාකර "උප්පැන්න සහතිකය", "ගමන් බලපත්‍රය", "විශ්‍රාම වැටුප", හෝ "TIN" පිළිබඳ විමසන්න, නැතහොත් සේවා නාමාවලිය පරීක්ෂා කරන්න.',
      'ta' =>
        'இந்தக் கேள்விக்கான சரிபார்க்கப்பட்ட வழிகாட்டுதல் தற்போது கிடைக்கவில்லை. "பிறப்புச் சான்றிதழ்", "கடவுச்சீட்டு", "ஓய்வூதியம்" அல்லது "TIN" பற்றி கேளுங்கள், அல்லது சேவைகள் பட்டியலைப் பார்க்கவும்.',
      _ =>
        'I do not have verified guidance for that request in this local preview. Try asking about Birth Certificate, Passport, Pension, or TIN registration, or browse the Services directory.',
    };
    return AssistantAnswer(
      answer: answer,
      language: lang,
      status: AssistantAnswerStatus.insufficientInformation,
      limitations: [_demoDisclaimer(lang)],
      isDemonstration: true,
    );
  }

  String _demoDisclaimer(String lang) {
    return switch (lang) {
      'si' =>
        'ආදර්ශ මඟපෙන්වීමක් පමණි (සේවාදායක AI API සම්බන්ධ කර නොමැත) — නිල තීරණයක් නොවේ.',
      'ta' =>
        'மாதிரி வழிகாட்டுதல் மட்டுமே (பின்தள AI API இணைக்கப்படவில்லை) — அதிகாரப்பூர்வ முடிவு அல்ல.',
      _ =>
        'Simulated local guidance only (backend AI API not connected) — not an official government decision.',
    };
  }
}

final assistantRepositoryProvider = Provider<AssistantRepository>((ref) {
  final config = ref.watch(appConfigProvider);
  if (config.useLiveAssistantApi) {
    final isAuthenticated = ref.watch(authSessionProvider).isAuthenticated;
    return ApiAssistantRepository(
      ref.watch(apiClientProvider),
      isAuthenticated: isAuthenticated,
    );
  }
  return const MockAssistantRepository();
});
