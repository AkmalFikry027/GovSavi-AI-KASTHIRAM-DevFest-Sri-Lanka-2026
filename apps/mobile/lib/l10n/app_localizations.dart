import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';

/// Supported GovSavi application languages aligned with `SupportedLanguage` on backend.
enum GovSaviLanguage {
  english('en', 'EN', 'English'),
  sinhala('si', 'සිං', 'සිංහල'),
  tamil('ta', 'தமி', 'தமிழ்');

  const GovSaviLanguage(this.code, this.shortBadge, this.nativeLabel);

  final String code;
  final String shortBadge;
  final String nativeLabel;

  Locale get locale => Locale(code);

  static GovSaviLanguage fromCode(String? code) {
    switch (code?.toLowerCase()) {
      case 'si':
        return GovSaviLanguage.sinhala;
      case 'ta':
        return GovSaviLanguage.tamil;
      default:
        return GovSaviLanguage.english;
    }
  }
}

/// Direct tri-lingual localizations (`en`, `si`, `ta`) matching the `.arb` bundles.
class AppLocalizations {
  AppLocalizations(this.locale);

  final Locale locale;

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  static const List<Locale> supportedLocales = [
    Locale('en'),
    Locale('si'),
    Locale('ta'),
  ];

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations) ??
        AppLocalizations(const Locale('en'));
  }

  String _pick(String en, String si, String ta) {
    switch (locale.languageCode) {
      case 'si':
        return si;
      case 'ta':
        return ta;
      default:
        return en;
    }
  }

  String get appTitle => 'GovSavi';
  String get welcomeGreeting => _pick(
        'Ayubowan · ආයුබෝවන් · வணக்கம்',
        'ආයුබෝවන් · සිංහල මාදිලිය',
        'வணக்கம் · தமிழ் பயன்முறை',
      );
  String get welcomeSubtitle => _pick(
        'Your inclusive guide to Sri Lankan government services.',
        'ශ්‍රී ලංකා රාජ්‍ය සේවා සඳහා ඔබේ පහසු මඟපෙන්වීම.',
        'இலங்கை அரசாங்க சேவைகளுக்கான உங்கள் வழிகாட்டி.',
      );
  String get continueAsGuest => _pick(
        'Browse services as guest',
        'අමුත්තෙකු ලෙස සේවා බලන්න',
        'விருந்தினராக சேவைகளைப் பார்க்கவும்',
      );
  String get signIn => _pick('Sign in', 'පිවිසෙන්න', 'உள்நுழையவும்');
  String get navHome => _pick('Home', 'මුල් පිටුව', 'முகப்பு');
  String get navServices => _pick('Services', 'සේවා', 'சேவைகள்');
  String get navGovAi => 'GovAI';
  String get navActivity => _pick('Activity', 'ක්‍රියාකාරකම්', 'செயல்பாடு');
  String get navProfile => _pick('Profile', 'ගිණුම', 'சுயவிவரம்');
  String get homeQuickCockpit =>
      _pick('Quick cockpit', 'ඉක්මන් පුවරුව', 'விரைவு பலகை');
  String get homePopularServices =>
      _pick('Popular services', 'ජනප්‍රිය සේවා', 'பிரபல சேவைகள்');
  String get homeViewAll =>
      _pick('View all', 'සියල්ල බලන්න', 'அனைத்தும் பார்க்க');
  String get homeAskGovAi => _pick(
        'Ask GovSavi',
        'GovSavi විමසන්න',
        'GovSavi-ஐ கேளுங்கள்',
      );
  String get homeAskGovAiDesc => _pick(
        'Instant guidance in Sinhala, Tamil, or English.',
        'සිංහල, දෙමළ හෝ ඉංග්‍රීසි භාෂාවෙන් උපදෙස්.',
        'சிங்களம், தமிழ் அல்லது ஆங்கிலத்தில் உடனடி உதவி.',
      );
  String get homeEmergencyTitle => _pick(
        'SL emergency numbers',
        'ශ්‍රී ලංකා හදිසි අංක',
        'இலங்கை அவசர எண்கள்',
      );
  String get homeEmergencyNumbers => _pick(
        '119 Police · 1990 Suwa Seriya · 1919 Gov Info',
        '119 පොලිසිය · 1990 සුවසැරිය · 1919 රාජ්‍ය තොරතුරු',
        '119 காவல்துறை · 1990 சுவசெரிய · 1919 அரசு தகவல்',
      );
  String get servicesTitle =>
      _pick('Government Services', 'රාජ්‍ය සේවා', 'அரசாங்க சேவைகள்');
  String get servicesSearchHint => _pick(
        'Search services (e.g. passport, TIN, pension)',
        'සේවා සොයන්න (උදා: ගමන් බලපත්‍රය, TIN, විශ්‍රාම වැටුප)',
        'சேவைகளைத் தேடுங்கள் (எ.கா. கடவுச்சீட்டு, TIN, ஓய்வூதியம்)',
      );
  String get servicesAllCategories => _pick('All', 'සියල්ල', 'அனைத்தும்');
  String get servicesDepartments =>
      _pick('Departments', 'දෙපාර්තමේන්තු', 'துறைகள்');
  String get servicesFree => _pick('Free', 'නොමිලේ', 'இலவசம்');
  String get servicesFeeApplied =>
      _pick('Fee applies', 'ගාස්තු අදාළ වේ', 'கட்டணம் உண்டு');
  String get servicesFallbackNotice => _pick(
        'Showing English fallback where translation is not yet available.',
        'පරිවර්තනය නොමැති ස්ථානවල ඉංග්‍රීසි පෙළ පෙන්වයි.',
        'மொழிபெயர்ப்பு இல்லாத இடங்களில் ஆங்கிலம் காட்டப்படுகிறது.',
      );
  String get servicesEmpty => _pick(
        'No matching services found.',
        'ගැළපෙන සේවා හමු නොවීය.',
        'பொருந்தும் சேவைகள் கிடைக்கவில்லை.',
      );
  String get serviceDetailEligibility =>
      _pick('Eligibility Criteria', 'සුදුසුකම්', 'தகுதி நிபந்தனைகள்');
  String get serviceDetailDocuments => _pick(
        'Required Documents',
        'අවශ්‍ය ලේඛන',
        'தேவையான ஆவணங்கள்',
      );
  String get serviceDetailSteps =>
      _pick('Application Steps', 'අයදුම් කිරීමේ පියවර', 'விண்ணப்பப் படிகள்');
  String get serviceDetailFees =>
      _pick('Fee Structure', 'ගාස්තු විස්තර', 'கட்டண விவரம்');
  String get serviceDetailProcessingTime =>
      _pick('Processing Time', 'සැකසුම් කාලය', 'செயலாக்க நேரம்');
  String get serviceDetailSource => _pick(
        'Source & Verification',
        'මූලාශ්‍රය සහ සත්‍යාපනය',
        'ஆதாரம் மற்றும் சரிபார்ப்பு',
      );
  String get serviceDetailMandatory =>
      _pick('Mandatory', 'අනිවාර්ය', 'கட்டாயம்');
  String get serviceDetailOptional =>
      _pick('Optional', 'විකල්ප', 'விருப்பத்தேர்வு');
  String get serviceDetailDemoNotice => _pick(
        'Prototype guide only — confirm current requirements with the responsible department.',
        'ආදර්ශ මඟපෙන්වීමක් පමණි — අදාළ දෙපාර්තමේන්තුවෙන් වත්මන් අවශ්‍යතා තහවුරු කරගන්න.',
        'மாதிரி வழிகாட்டி மட்டுமே — தற்போதைய தேவைகளை சம்பந்தப்பட்ட துறையில் உறுதிப்படுத்தவும்.',
      );
  String get retry => _pick('Retry', 'නැවත උත්සාහ කරන්න', 'மீண்டும் முயற்சிக்கவும்');
  String get loading => _pick('Loading...', 'පූරණය වෙමින්...', 'ஏற்றுகிறது...');
  String get offlineOrError => _pick(
        'Unable to reach GovSavi server. Check your connection.',
        'GovSavi සේවාදායකයට සම්බන්ධ විය නොහැක. අන්තර්ජාල සබඳතාව පරීක්ෂා කරන්න.',
        'GovSavi சேவையகத்தை அணுக முடியவில்லை. இணைப்பைச் சரிபார்க்கவும்.',
      );
  String get accessibilityTitle => _pick(
        'Accessibility & Language',
        'ප්‍රවේශ්‍යතාව සහ භාෂාව',
        'அணுகல்தன்மை மற்றும் மொழி',
      );
  String get accessibilityLargerText =>
      _pick('Larger text', 'විශාල අකුරු', 'பெரிய எழுத்து');
  String get accessibilityHighContrast =>
      _pick('High contrast', 'ඉහළ වර්ණ වෙනස', 'உயர் மாறுபாடு');
  String get accessibilityVoiceGuidance =>
      _pick('Voice guidance cues', 'හඬ මඟපෙන්වීම', 'குரல் வழிகாட்டுதல்');
  String get accessibilityScreenReaderHints =>
      _pick('Screen-reader hints', 'තිර කියවන ඉඟි', 'திரை வாசிப்பான் குறிப்புகள்');
  String get accessibilityDarkMode =>
      _pick('Dark mode', 'අඳුරු මාදිලිය', 'இருண்ட பயன்முறை');
  String get languageLabel => _pick('Language', 'භාෂාව', 'மொழி');
  String get guestBadge =>
      _pick('Guest mode', 'අමුත්තාගේ මාදිලිය', 'விருந்தினர் பயன்முறை');
  String get govAiPlaceholderTitle =>
      _pick('GovAI Assistant', 'GovAI සහායක', 'GovAI உதவியாளர்');
  String get govAiPlaceholderBody => _pick(
        'Grounded AI Q&A will connect once the backend assistant endpoint is released.',
        'සේවාදායක API සක්‍රිය කළ පසු AI ප්‍රශ්න හා පිළිතුරු සම්බන්ධ වනු ඇත.',
        'பின்தள API வெளியிடப்பட்டவுடன் AI கேள்வி-பதில் இணைக்கப்படும்.',
      );
  String get activityPlaceholderTitle => _pick(
        'Application Activity',
        'අයදුම්පත් ක්‍රියාකාරකම්',
        'விண்ணப்ப செயல்பாடு',
      );
  String get activityPlaceholderBody => _pick(
        'Drafts and simulated submissions will appear here once application APIs are active.',
        'අයදුම්පත් සේවා සක්‍රිය වූ පසු ඔබේ කෙටුම්පත් මෙහි පෙන්වනු ඇත.',
        'விண்ணப்ப சேவைகள் இயக்கப்பட்டவுடன் உங்கள் வரைவுகள் இங்கே தோன்றும்.',
      );
  String get profileTitle =>
      _pick('Citizen Profile', 'පුරවැසි ගිණුම', 'குடிமகன் சுயவிவரம்');
  String get serverHealthChecking => _pick(
        'Checking backend connection...',
        'සේවාදායක සබඳතාව පරීක්ෂා කරමින්...',
        'சேவையக இணைப்பைச் சரிபார்க்கிறது...',
      );
  String get serverHealthOnline => _pick(
        'Backend connected',
        'සේවාදායකය සම්බන්ධයි',
        'சேவையகம் இணைக்கப்பட்டது',
      );
  String get serverHealthOffline => _pick(
        'Backend unreachable',
        'සේවාදායකය සම්බන්ධ නැත',
        'சேவையகம் இணைக்கப்படவில்லை',
      );
}

class _AppLocalizationsDelegate extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  bool isSupported(Locale locale) =>
      ['en', 'si', 'ta'].contains(locale.languageCode);

  @override
  Future<AppLocalizations> load(Locale locale) =>
      SynchronousFuture<AppLocalizations>(AppLocalizations(locale));

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}
