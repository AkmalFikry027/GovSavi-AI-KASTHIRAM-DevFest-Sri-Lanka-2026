import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

void main() {
  test('AppLocalizations returns English, Sinhala, and Tamil Unicode strings',
      () {
    final en = AppLocalizations(const Locale('en'));
    final si = AppLocalizations(const Locale('si'));
    final ta = AppLocalizations(const Locale('ta'));

    expect(en.servicesTitle, 'Government Services');
    expect(si.servicesTitle, 'රාජ්‍ය සේවා');
    expect(ta.servicesTitle, 'அரசாங்க சேவைகள்');
    expect(en.emailLabel, 'Email');
    expect(si.emailLabel, 'විද්‍යුත් තැපෑල');
    expect(ta.emailLabel, 'மின்னஞ்சல்');
    expect(en.passwordLabel, 'Password');
    expect(si.passwordLabel, 'මුරපදය');
    expect(ta.passwordLabel, 'கடவுச்சொல்');
    expect(en.authCreateAccountTitle, 'Create your account');
    expect(si.authCreateAccountTitle, 'ගිණුමක් සාදන්න');
    expect(ta.authCreateAccountTitle, 'கணக்கை உருவாக்கவும்');
    expect(en.authSessionExpired,
        'Your session expired. Sign in again to continue.');
    expect(si.authSessionExpired,
        'ඔබගේ සැසිය කල් ඉකුත් විය. ඉදිරියට යාමට නැවත පිවිසෙන්න.');
    expect(ta.authSessionExpired,
        'உங்கள் அமர்வு காலாவதியானது. தொடர மீண்டும் உள்நுழையவும்.');
    expect(en.clear, 'Clear');
    expect(si.clear, 'මකන්න');
    expect(ta.clear, 'அழி');

    expect(en.govAiQuickBirth, 'Birth certificate');
    expect(si.govAiQuickBirth, 'උප්පැන්න සහතිකය');
    expect(ta.govAiQuickBirth, 'பிறப்புச் சான்றிதழ்');

    expect(en.govAiOpenService, 'Open service guide');
    expect(si.govAiOpenService, 'සේවා විස්තර බලන්න');
    expect(ta.govAiOpenService, 'சேவை வழிகாட்டியைத் திற');
    expect(
      en.govAiConnectionError,
      'GovAI is temporarily unavailable. Check your connection and retry.',
    );
    expect(
      si.govAiConnectionError,
      'GovAI සේවාව තාවකාලිකව ලබාගත නොහැක. සම්බන්ධතාව පරීක්ෂා කර නැවත උත්සාහ කරන්න.',
    );
    expect(
      ta.govAiConnectionError,
      'GovAI சேவை தற்காலிகமாக கிடைக்கவில்லை. இணைப்பைச் சரிபார்த்து மீண்டும் முயற்சிக்கவும்.',
    );
    expect(
      en.govAiRateLimited,
      'Too many requests right now. Wait a little before trying again.',
    );
    expect(
      si.govAiRateLimited,
      'දැනට ඉල්ලීම් වැඩිය. නැවත උත්සාහ කිරීමට පෙර ටික වේලාවක් රැඳී සිටින්න.',
    );
    expect(
      ta.govAiRateLimited,
      'தற்போது பல கோரிக்கைகள் உள்ளன. மீண்டும் முயற்சிக்கும் முன் சிறிது நேரம் காத்திருக்கவும்.',
    );
    expect(
        en.identityAssuranceState('simulated_verified'), 'Simulated verified');
    expect(si.identityAssuranceState('simulated_verified'),
        'අනුකරණයෙන් තහවුරු විය');
    expect(ta.identityAssuranceState('simulated_verified'),
        'புனையப்பட்டு சரிபார்க்கப்பட்டது');
    expect(en.identityEffectiveState(false), 'No');
    expect(si.identityEffectiveState(false), 'නැත');
    expect(ta.identityEffectiveState(false), 'இல்லை');
    expect(
      en.govAiDemoAnswerBadge,
      'Demonstration information · Not an official government decision',
    );
    expect(
      si.govAiDemoAnswerBadge,
      'නිරූපණ තොරතුරු · නිල රාජ්‍ය තීරණයක් නොවේ',
    );
    expect(
      ta.govAiDemoAnswerBadge,
      'செயல்விளக்கத் தகவல் · அதிகாரப்பூர்வ அரசு முடிவு அல்ல',
    );

    expect(en.lifeNavigatorTitle, 'Life Navigator');
    expect(si.lifeNavigatorTitle, 'ජීවිත මඟපෙන්වන්නා');
    expect(ta.lifeNavigatorTitle, 'வாழ்க்கை வழிகாட்டி');

    expect(en.lifeNavigatorOpenService, 'Open service details');
    expect(si.lifeNavigatorOpenService, 'සේවා විස්තර විවෘත කරන්න');
    expect(ta.lifeNavigatorOpenService, 'சேவை விவரங்களைத் திற');

    expect(en.lifeNavigatorClearSearch, 'Clear');
    expect(si.lifeNavigatorClearSearch, 'මකන්න');
    expect(ta.lifeNavigatorClearSearch, 'அழி');

    expect(
        en.lifeNavigatorQueryTooShort, 'Please enter at least 2 characters.');
    expect(si.lifeNavigatorQueryTooShort,
        'කරුණාකර අවම වශයෙන් අක්ෂර 2ක් ඇතුළත් කරන්න.');
    expect(ta.lifeNavigatorQueryTooShort, 'குறைந்தது 2 எழுத்துகளை உள்ளிடவும்.');

    expect(en.lifeNavigatorLoadError, 'Unable to load life events right now.');
    expect(si.lifeNavigatorLoadError, 'දැනට ජීවිත අවස්ථා පූරණය කළ නොහැක.');
    expect(ta.lifeNavigatorLoadError,
        'தற்போது வாழ்க்கை நிகழ்வுகளை ஏற்ற முடியவில்லை.');

    expect(en.journeyPlannerTitle, 'Journey Planner');
    expect(si.journeyPlannerTitle, 'ගමන් සැලසුම්කරු');
    expect(ta.journeyPlannerTitle, 'பயணத் திட்டமிடல்');
    expect(en.journeyPlannerPlanService, 'Plan this service');
    expect(si.journeyPlannerPlanService, 'මෙම සේවාව සැලසුම් කරන්න');
    expect(
        ta.journeyPlannerPlanService, 'இந்தச் சேவைக்கான திட்டத்தைப் பாருங்கள்');
    expect(
      en.serviceDetailFeeStatus('not_listed'),
      'Fee information status: not listed',
    );
    expect(
      si.serviceDetailFeeStatus('not_listed'),
      'ගාස්තු තොරතුරු තත්ත්වය: ලැයිස්තුගත කර නැත',
    );
    expect(
      ta.serviceDetailFeeStatus('not_listed'),
      'கட்டணத் தகவல் நிலை: பட்டியலிடப்படவில்லை',
    );
    expect(
      en.serviceDetailSourceReviewSummary('verified', '2026-12-08'),
      'verified · Last reviewed: 2026-12-08',
    );
    expect(
      en.journeyPlannerDisclaimer,
      'This preview is for information only. It does not confirm eligibility or submit an application.',
    );
    expect(
      si.journeyPlannerDisclaimer,
      'මෙම පෙරදසුන තොරතුරු සඳහා පමණි. එය සුදුසුකම් තහවුරු කිරීමක් හෝ අයදුම්පතක් ඉදිරිපත් කිරීමක් නොවේ.',
    );
    expect(
      ta.journeyPlannerDisclaimer,
      'இந்த முன்னோட்டம் தகவலுக்காக மட்டுமே. இது தகுதியை உறுதிப்படுத்தவோ விண்ணப்பத்தைச் சமர்ப்பிக்கவோ இல்லை.',
    );
  });

  test(
      'AccessibilitySettingsNotifier cycles languages and maps backend payload',
      () async {
    final container = ProviderContainer();
    addTearDown(container.dispose);

    final notifier = container.read(accessibilitySettingsProvider.notifier);
    await notifier.setLargerText(true);
    await notifier.setVoiceGuidance(true);
    await notifier.cycleLanguage();

    final state = container.read(accessibilitySettingsProvider);
    expect(state.language, GovSaviLanguage.sinhala);
    expect(state.textScaleFactor, 1.25);
    expect(state.toBackendAccessibilityJson(), {
      'larger_text': true,
      'high_contrast': false,
      'voice_guidance': true,
      'screen_reader_hints': false,
    });
  });

  testWidgets('voice guidance marks status updates as live regions',
      (tester) async {
    final semantics = tester.ensureSemantics();

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          accessibilitySettingsProvider.overrideWith(
            _SettingsNotifier.new,
          ),
        ],
        child: MaterialApp(
          home: Scaffold(
            body: GovSaviStatusBadge.warning(label: 'Saved'),
          ),
        ),
      ),
    );

    final badge = tester.getSemantics(find.bySemanticsLabel('Saved'));
    expect(
      badge.getSemanticsData().flagsCollection.isLiveRegion,
      isTrue,
    );
    semantics.dispose();
  });

  testWidgets('screen-reader hints label the action on interactive cards',
      (tester) async {
    final semantics = tester.ensureSemantics();

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          accessibilitySettingsProvider.overrideWith(
            _SettingsNotifier.new,
          ),
        ],
        child: MaterialApp(
          locale: const Locale('en'),
          home: Scaffold(
            body: GovSaviCard(
              onTap: () {},
              child: const Text('Passport service'),
            ),
          ),
        ),
      ),
    );

    final card = tester.getSemantics(find.bySemanticsLabel('Passport service'));
    expect(
      card.getSemanticsData().hint,
      'Activates this item',
    );
    semantics.dispose();
  });
}

class _SettingsNotifier extends AccessibilitySettingsNotifier {
  @override
  AccessibilitySettingsState build() => const AccessibilitySettingsState(
        voiceGuidance: true,
        screenReaderHints: true,
      );
}
