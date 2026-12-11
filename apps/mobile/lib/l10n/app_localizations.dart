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
  String get emailLabel => _pick('Email', 'විද්‍යුත් තැපෑල', 'மின்னஞ்சல்');
  String get passwordLabel => _pick('Password', 'මුරපදය', 'கடவுச்சொல்');
  String get signInNotConfigured => _pick(
        'Sign-in is not set up yet. You can browse public services as a guest.',
        'පිවිසීම තවම සකස් කර නැත. අමුත්තෙකු ලෙස පොදු සේවා බලන්න.',
        'உள்நுழைவு இன்னும் அமைக்கப்படவில்லை. விருந்தினராக பொதுச் சேவைகளைப் பார்க்கலாம்.',
      );
  String get authCreateAccountTitle =>
      _pick('Create your account', 'ගිණුමක් සාදන්න', 'கணக்கை உருவாக்கவும்');
  String get authDisplayNameOptional => _pick(
        'Name (optional)',
        'නම (විකල්ප)',
        'பெயர் (விருப்பம்)',
      );
  String get authConfirmPassword => _pick('Confirm password',
      'මුරපදය තහවුරු කරන්න', 'கடவுச்சொல்லை உறுதிப்படுத்தவும்');
  String get authForgotPassword => _pick(
        'Forgot password?',
        'මුරපදය අමතකද?',
        'கடவுச்சொல்லை மறந்துவிட்டீர்களா?',
      );
  String get authCreateAccount =>
      _pick('Create account', 'ගිණුම සාදන්න', 'கணக்கை உருவாக்கவும்');
  String get authAlreadyHaveAccount => _pick(
        'Already have an account? Sign in',
        'දැනටමත් ගිණුමක් තිබේද? පිවිසෙන්න',
        'ஏற்கனவே கணக்கு உள்ளதா? உள்நுழையவும்',
      );
  String get authNoAccount => _pick(
        'New to GovSavi? Create an account',
        'GovSavi වෙත අලුත්ද? ගිණුමක් සාදන්න',
        'GovSavi-க்கு புதியவரா? கணக்கை உருவாக்கவும்',
      );
  String get authEmailRequired => _pick(
      'Enter your email address.',
      'විද්‍යුත් තැපැල් ලිපිනය ඇතුළත් කරන්න.',
      'மின்னஞ்சல் முகவரியை உள்ளிடவும்.');
  String get authEmailInvalid => _pick(
        'Enter a valid email address.',
        'වලංගු විද්‍යුත් තැපැල් ලිපිනයක් ඇතුළත් කරන්න.',
        'சரியான மின்னஞ்சல் முகவரியை உள்ளிடவும்.',
      );
  String get authPasswordRequired => _pick('Enter your password.',
      'මුරපදය ඇතුළත් කරන්න.', 'கடவுச்சொல்லை உள்ளிடவும்.');
  String get authPasswordTooShort => _pick(
        'Use at least 8 characters.',
        'අවම වශයෙන් අක්ෂර 8ක් භාවිතා කරන්න.',
        'குறைந்தது 8 எழுத்துகளைப் பயன்படுத்தவும்.',
      );
  String get authPasswordMismatch => _pick(
        'The passwords do not match.',
        'මුරපද ගැළපෙන්නේ නැත.',
        'கடவுச்சொற்கள் பொருந்தவில்லை.',
      );
  String get authTogglePasswordVisibility => _pick(
        'Show or hide password',
        'මුරපදය පෙන්වන්න හෝ සඟවන්න',
        'கடவுச்சொல்லைக் காட்டு அல்லது மறை',
      );
  String get authResetPassword => _pick('Send reset link',
      'යළි සැකසීමේ සබැඳිය යවන්න', 'மீட்டமைப்பு இணைப்பை அனுப்பு');
  String get authResetSent => _pick(
        'If an account exists for that address, a password reset email will be sent.',
        'එම ලිපිනයට ගිණුමක් තිබේ නම් මුරපදය යළි සැකසීමේ විද්‍යුත් තැපෑලක් යවනු ඇත.',
        'அந்த முகவரிக்கு கணக்கு இருந்தால், கடவுச்சொல் மீட்டமைப்பு மின்னஞ்சல் அனுப்பப்படும்.',
      );
  String get authResetDisclosure => _pick(
        'Enter your email and we will send password recovery instructions if an account is registered.',
        'ඔබගේ විද්‍යුත් තැපෑල ඇතුළත් කරන්න. ගිණුමක් ලියාපදිංචි කර ඇත්නම් යළි ලබාගැනීමේ උපදෙස් එවනු ඇත.',
        'மின்னஞ்சலை உள்ளிடவும். கணக்கு பதிவு செய்யப்பட்டிருந்தால் மீட்பு வழிமுறைகள் அனுப்பப்படும்.',
      );
  String get authSigningIn =>
      _pick('Signing in...', 'පිවිසෙමින්...', 'உள்நுழைகிறது...');
  String get authCreatingAccount => _pick(
      'Creating account...', 'ගිණුම සාදමින්...', 'கணக்கை உருவாக்குகிறது...');
  String get authAccountSetupTitle => _pick('Setting up your account',
      'ඔබගේ ගිණුම සකසමින්', 'உங்கள் கணக்கை அமைக்கிறது');
  String get authAccountSetupBody => _pick(
        'Your preferences are being saved securely.',
        'ඔබගේ මනාප ආරක්ෂිතව සුරකිමින් පවතී.',
        'உங்கள் விருப்பத்தேர்வுகள் பாதுகாப்பாகச் சேமிக்கப்படுகின்றன.',
      );
  String get authAccountSetupFailed => _pick(
        'Your sign-in is active, but account setup could not finish. Check your connection and retry.',
        'ඔබ පිවිසී ඇත, නමුත් ගිණුම සැකසීම අවසන් කළ නොහැකි විය. සම්බන්ධතාව පරීක්ෂා කර නැවත උත්සාහ කරන්න.',
        'நீங்கள் உள்நுழைந்துள்ளீர்கள்; ஆனால் கணக்கு அமைப்பை முடிக்க முடியவில்லை. இணைப்பைச் சரிபார்த்து மீண்டும் முயற்சிக்கவும்.',
      );
  String get authInvalidCredentials => _pick(
        'The email or password is incorrect.',
        'විද්‍යුත් තැපෑල හෝ මුරපදය වැරදියි.',
        'மின்னஞ்சல் அல்லது கடவுச்சொல் தவறானது.',
      );
  String get authEmailAlreadyInUse => _pick(
        'An account already uses this email. Try signing in.',
        'මෙම විද්‍යුත් තැපෑලට දැනටමත් ගිණුමක් ඇත. පිවිසීමට උත්සාහ කරන්න.',
        'இந்த மின்னஞ்சலுக்கு ஏற்கனவே கணக்கு உள்ளது. உள்நுழைய முயற்சிக்கவும்.',
      );
  String get authWeakPassword => _pick(
        'Choose a stronger password with at least 8 characters.',
        'අවම වශයෙන් අක්ෂර 8ක් සහිත ශක්තිමත් මුරපදයක් තෝරන්න.',
        'குறைந்தது 8 எழுத்துகள் கொண்ட வலுவான கடவுச்சொல்லைத் தேர்ந்தெடுக்கவும்.',
      );
  String get authTooManyRequests => _pick(
        'Too many attempts. Wait a little and try again.',
        'උත්සාහයන් වැඩිය. ටික වේලාවක් රැඳී නැවත උත්සාහ කරන්න.',
        'பல முயற்சிகள். சிறிது நேரம் காத்திருந்து மீண்டும் முயற்சிக்கவும்.',
      );
  String get authNetworkError => _pick(
        'The authentication service is unavailable. Check your connection and retry.',
        'සත්‍යාපන සේවාව ලබාගත නොහැක. සම්බන්ධතාව පරීක්ෂා කර නැවත උත්සාහ කරන්න.',
        'அங்கீகார சேவை கிடைக்கவில்லை. இணைப்பைச் சரிபார்த்து மீண்டும் முயற்சிக்கவும்.',
      );
  String get authGenericError => _pick(
        'We could not complete that authentication request. Please try again.',
        'එම සත්‍යාපන ඉල්ලීම සම්පූර්ණ කළ නොහැකි විය. නැවත උත්සාහ කරන්න.',
        'அந்த அங்கீகாரக் கோரிக்கையை முடிக்க முடியவில்லை. மீண்டும் முயற்சிக்கவும்.',
      );
  String get authRecentPasswordTitle => _pick(
        'Confirm your password',
        'ඔබගේ මුරපදය තහවුරු කරන්න',
        'உங்கள் கடவுச்சொல்லை உறுதிப்படுத்தவும்',
      );
  String get authRecentPasswordBody => _pick(
        'For your security, sign in again before this sensitive action.',
        'ඔබගේ ආරක්ෂාව සඳහා, මෙම සංවේදී ක්‍රියාවට පෙර නැවත පිවිසෙන්න.',
        'உங்கள் பாதுகாப்பிற்காக, இந்த முக்கியமான செயலுக்கு முன் மீண்டும் உள்நுழையவும்.',
      );
  String get authSessionExpired => _pick(
        'Your session expired. Sign in again to continue.',
        'ඔබගේ සැසිය කල් ඉකුත් විය. ඉදිරියට යාමට නැවත පිවිසෙන්න.',
        'உங்கள் அமர்வு காலாவதியானது. தொடர மீண்டும் உள்நுழையவும்.',
      );
  String get authPleaseEnterPassword => _pick(
        'Enter your password to continue.',
        'ඉදිරියට යාමට මුරපදය ඇතුළත් කරන්න.',
        'தொடர உங்கள் கடவுச்சொல்லை உள்ளிடவும்.',
      );
  String get clear => _pick('Clear', 'මකන්න', 'அழி');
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
  String homeGreetingForName(String name) => _pick(
        'Welcome back, {name}',
        'නැවත සාදරයෙන් පිළිගනිමු, {name}',
        'மீண்டும் வரவேற்கிறோம், {name}',
      ).replaceAll('{name}', name);
  String get homeSearchServices => _pick(
        'Search government services',
        'රාජ්‍ය සේවා සොයන්න',
        'அரசுச் சேவைகளைத் தேடுங்கள்',
      );
  String get homeSavedJourneys => _pick(
      'Your saved journeys', 'ඔබේ සුරැකි ගමන්', 'உங்கள் சேமித்த பயணங்கள்');
  String get homeRecentActivity =>
      _pick('Recent activity', 'මෑත ක්‍රියාකාරකම්', 'சமீபத்திய செயல்பாடு');
  String get homeNoSavedJourneys => _pick(
        'No journeys saved yet.',
        'තවම ගමන් කිසිවක් සුරැකී නැත.',
        'பயணங்கள் எதுவும் இன்னும் சேமிக்கப்படவில்லை.',
      );
  String get homeNoRecentActivity => _pick(
        'Your recent drafts and application updates will appear here.',
        'ඔබේ මෑත කෙටුම්පත් සහ අයදුම්පත් යාවත්කාලීන මෙහි පෙන්වනු ඇත.',
        'உங்கள் சமீபத்திய வரைவுகள் மற்றும் விண்ணப்பப் புதுப்பிப்புகள் இங்கே தோன்றும்.',
      );
  String get homeSignInForPersonalized => _pick(
        'Sign in to see your saved journeys and activity.',
        'ඔබේ සුරැකි ගමන් සහ ක්‍රියාකාරකම් බැලීමට පිවිසෙන්න.',
        'உங்கள் சேமித்த பயணங்கள் மற்றும் செயல்பாட்டைப் பார்க்க உள்நுழையவும்.',
      );
  String get servicesFilterDepartment => _pick(
        'Filter by department',
        'දෙපාර්තමේන්තුව අනුව පෙරන්න',
        'துறையின்படி வடிகட்டு',
      );
  String get servicesAllDepartments => _pick(
        'All departments',
        'සියලු දෙපාර්තමේන්තු',
        'அனைத்து துறைகளும்',
      );
  String get servicesBrowseDepartment => _pick(
        'Browse department services',
        'දෙපාර්තමේන්තු සේවා බලන්න',
        'துறைச் சேவைகளைப் பார்க்கவும்',
      );
  String get servicesOfflineCache => _pick(
        'Offline copy · last available public catalogue data',
        'අන්තර්ජාලය නොමැති පිටපත · අවසන් වරට ලබාගත් පොදු සේවා දත්ත',
        'இணைப்பில்லா நகல் · கடைசியாகக் கிடைத்த பொதுப் பட்டியல் தரவு',
      );
  String get serviceDetailOfficialReferences => _pick(
        'Official government references',
        'නිල රාජ්‍ය මූලාශ්‍ර',
        'அதிகாரப்பூர்வ அரசுக் குறிப்புகள்',
      );
  String get serviceDetailOpenReference => _pick(
        'Open official reference',
        'නිල මූලාශ්‍රය විවෘත කරන්න',
        'அதிகாரப்பூர்வ குறிப்பைத் திறக்கவும்',
      );
  String get serviceDetailLinkUnavailable => _pick(
        'This official link could not be opened.',
        'මෙම නිල සබැඳිය විවෘත කළ නොහැකි විය.',
        'இந்த அதிகாரப்பூர்வ இணைப்பைத் திறக்க முடியவில்லை.',
      );
  String get profileEdit =>
      _pick('Edit profile', 'පැතිකඩ සංස්කරණය කරන්න', 'சுயவிவரத்தைத் திருத்து');
  String get profileDisplayName =>
      _pick('Display name', 'පෙන්වන නම', 'காட்டப்படும் பெயர்');
  String get profileSave =>
      _pick('Save profile', 'පැතිකඩ සුරකින්න', 'சுயவிவரத்தைச் சேமி');
  String get profileNameRequired => _pick(
        'Enter a display name.',
        'පෙන්වන නමක් ඇතුළත් කරන්න.',
        'காட்டப்படும் பெயரை உள்ளிடவும்.',
      );
  String get profileSaved => _pick(
      'Profile saved.', 'පැතිකඩ සුරකින ලදී.', 'சுயவிவரம் சேமிக்கப்பட்டது.');
  String get voiceReadAnswer =>
      _pick('Read answer aloud', 'පිළිතුර හඬින් කියවන්න', 'பதிலை உரக்கப் படி');
  String get voiceStopPlayback =>
      _pick('Stop playback', 'වාදනය නවත්වන්න', 'ஒலிப்பதை நிறுத்து');
  String get voicePlaybackUnavailable => _pick(
        'An offline voice for this language is not installed on this device.',
        'මෙම භාෂාව සඳහා නොබැඳි හඬක් මෙම උපාංගයේ ස්ථාපනය කර නැත.',
        'இந்த மொழிக்கான இணையமில்லா குரல் இந்தச் சாதனத்தில் நிறுவப்படவில்லை.',
      );
  String get remindersTitle =>
      _pick('Device reminders', 'උපාංග මතක් කිරීම්', 'சாதன நினைவூட்டல்கள்');
  String get remindersDeviceOnly => _pick(
        'These reminders are stored and scheduled only on this device.',
        'මෙම මතක් කිරීම් මෙම උපාංගයේ පමණක් සුරැකී සහ සැලසුම් කර ඇත.',
        'இந்த நினைவூட்டல்கள் இந்தச் சாதனத்தில் மட்டுமே சேமிக்கப்பட்டு திட்டமிடப்படும்.',
      );
  String get remindersSchedule => _pick('Schedule reminder',
      'මතක් කිරීමක් සැලසුම් කරන්න', 'நினைவூட்டலைத் திட்டமிடு');
  String get remindersScheduleDescription => _pick(
        'Get a reminder to review your GovSavi service progress.',
        'ඔබේ GovSavi සේවා ප්‍රගතිය සමාලෝචනය කිරීමට මතක් කිරීමක් ලබාගන්න.',
        'உங்கள் GovSavi சேவை முன்னேற்றத்தைப் பார்க்க நினைவூட்டலைப் பெறுங்கள்.',
      );
  String get remindersDate =>
      _pick('Reminder date', 'මතක් කිරීමේ දිනය', 'நினைவூட்டல் தேதி');
  String get remindersTime =>
      _pick('Reminder time', 'මතක් කිරීමේ වේලාව', 'நினைவூட்டல் நேரம்');
  String get remindersScheduled => _pick(
      'Reminder scheduled on this device.',
      'මෙම උපාංගයේ මතක් කිරීම සැලසුම් කරන ලදී.',
      'இந்தச் சாதனத்தில் நினைவூட்டல் திட்டமிடப்பட்டது.');
  String get remindersPermissionDenied => _pick(
        'Notification permission is needed to schedule a reminder.',
        'මතක් කිරීමක් සැලසුම් කිරීමට දැනුම්දීම් අවසරය අවශ්‍යයි.',
        'நினைவூட்டலைத் திட்டமிட அறிவிப்பு அனுமதி தேவை.',
      );
  String get remindersPastDate => _pick(
        'Choose a future date and time.',
        'අනාගත දිනයක් සහ වේලාවක් තෝරන්න.',
        'எதிர்கால தேதி மற்றும் நேரத்தைத் தேர்ந்தெடுக்கவும்.',
      );
  String get remindersNoItems => _pick(
        'No device reminders scheduled.',
        'උපාංග මතක් කිරීම් කිසිවක් සැලසුම් කර නැත.',
        'சாதன நினைவூட்டல்கள் எதுவும் திட்டமிடப்படவில்லை.',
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
  String serviceDetailFeeStatus(String status) {
    final localizedStatus = switch (status) {
      'verified' => _pick('verified', 'තහවුරු කර ඇත', 'சரிபார்க்கப்பட்டது'),
      'not_listed' =>
        _pick('not listed', 'ලැයිස්තුගත කර නැත', 'பட்டியலிடப்படவில்லை'),
      'unverified' =>
        _pick('unverified', 'තහවුරු කර නැත', 'சரிபார்க்கப்படவில்லை'),
      _ => _pick('unavailable', 'ලබා ගත නොහැක', 'கிடைக்கவில்லை'),
    };
    return _pick(
      'Fee information status: {status}',
      'ගාස්තු තොරතුරු තත්ත්වය: {status}',
      'கட்டணத் தகவல் நிலை: {status}',
    ).replaceAll('{status}', localizedStatus);
  }

  String serviceDetailSourceReviewSummary(String status, String date) => _pick(
        '{status} · Last reviewed: {date}',
        '{status} · අවසන් වරට සමාලෝචනය කළේ: {date}',
        '{status} · கடைசியாக மதிப்பாய்வு செய்தது: {date}',
      ).replaceAll('{status}', status).replaceAll('{date}', date);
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
  String get retry =>
      _pick('Retry', 'නැවත උත්සාහ කරන්න', 'மீண்டும் முயற்சிக்கவும்');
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
  String get accessibilityScreenReaderHints => _pick(
      'Screen-reader hints', 'තිර කියවන ඉඟි', 'திரை வாசிப்பான் குறிப்புகள்');
  String get accessibilityCardActionHint => _pick(
        'Activates this item',
        'මෙම අංගය සක්‍රිය කරයි',
        'இந்த உருப்படியைச் செயல்படுத்தும்',
      );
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
  String get govAiSubtitle => _pick(
        'Sinhala · Tamil · English',
        'සිංහල · දෙමළ · ඉංග්‍රීසි',
        'சிங்களம் · தமிழ் · ஆங்கிலம்',
      );
  String get govAiSimulatedBadge => _pick(
        'Simulated local guidance · Backend AI API not connected',
        'ආදර්ශ මඟපෙන්වීම · සේවාදායක AI API සම්බන්ධ කර නොමැත',
        'மாதிரி வழிகாட்டல் · பின்தள AI API இணைக்கப்படவில்லை',
      );
  String get govAiPrivacyReminder => _pick(
        'Do not share NIC numbers, passwords, OTPs, or personal records here.',
        'NIC අංක, මුරපද, OTP හෝ පෞද්ගලික විස්තර මෙහි ඇතුළත් නොකරන්න.',
        'NIC எண்கள், கடவுச்சொற்கள், OTP அல்லது தனிப்பட்ட விவரங்களை இங்கே பகிர வேண்டாம்.',
      );
  String get govAiWelcomeCardTitle => _pick(
        'How can GovAI help you today?',
        'අද GovAI ඔබට කෙසේ උදව් කළ හැකිද?',
        'இன்று GovAI உங்களுக்கு எவ்வாறு உதவ முடியும்?',
      );
  String get govAiWelcomeCardBody => _pick(
        'Tap a quick topic below or type a question about Sri Lankan public services.',
        'පහත ඉක්මන් මාතෘකාවක් තෝරන්න හෝ රාජ්‍ය සේවා පිළිබඳ ප්‍රශ්නයක් ටයිප් කරන්න.',
        'கீழே உள்ள விரைவு தலைப்பைத் தட்டவும் அல்லது அரசு சேவைகள் பற்றி கேள்வி கேட்கவும்.',
      );
  String get govAiInputHint => _pick(
        'Ask a question...',
        'ප්‍රශ්නයක් අසන්න...',
        'கேள்வி கேளுங்கள்...',
      );
  String get govAiSendLabel => _pick('Send', 'යවන්න', 'அனுப்பு');
  String get govAiClearChat =>
      _pick('Clear chat', 'සංවාදය මකන්න', 'உரையாடலை அழி');
  String get govAiQuickBirth =>
      _pick('Birth certificate', 'උප්පැන්න සහතිකය', 'பிறப்புச் சான்றிதழ்');
  String get govAiQuickPassport =>
      _pick('Passport renewal', 'ගමන් බලපත්‍රය', 'கடவுச்சீட்டு');
  String get govAiQuickPension =>
      _pick('Senior pension', 'විශ්‍රාම වැටුප', 'ஓய்வூதியம்');
  String get govAiQuickTin =>
      _pick('TIN registration', 'TIN ලියාපදිංචිය', 'TIN பதிவு');
  String get govAiSourcesLabel => _pick('Sources', 'මූලාශ්‍ර', 'ஆதாரங்கள்');
  String get govAiOpenService => _pick(
      'Open service guide', 'සේවා විස්තර බලන්න', 'சேவை வழிகாட்டியைத் திற');
  String get govAiConnectionError => _pick(
        'GovAI is temporarily unavailable. Check your connection and retry.',
        'GovAI සේවාව තාවකාලිකව ලබාගත නොහැක. සම්බන්ධතාව පරීක්ෂා කර නැවත උත්සාහ කරන්න.',
        'GovAI சேவை தற்காலிகமாக கிடைக்கவில்லை. இணைப்பைச் சரிபார்த்து மீண்டும் முயற்சிக்கவும்.',
      );
  String get govAiRequestError => _pick(
        'GovAI could not complete that request. Please retry.',
        'GovAI හට එම ඉල්ලීම සම්පූර්ණ කළ නොහැකි විය. නැවත උත්සාහ කරන්න.',
        'GovAI அந்தக் கோரிக்கையை நிறைவேற்ற முடியவில்லை. மீண்டும் முயற்சிக்கவும்.',
      );
  String get govAiRateLimited => _pick(
        'Too many requests right now. Wait a little before trying again.',
        'දැනට ඉල්ලීම් වැඩිය. නැවත උත්සාහ කිරීමට පෙර ටික වේලාවක් රැඳී සිටින්න.',
        'தற்போது பல கோரிக்கைகள் உள்ளன. மீண்டும் முயற்சிக்கும் முன் சிறிது நேரம் காத்திருக்கவும்.',
      );
  String get govAiExplainSimply =>
      _pick('Explain simply', 'සරලව පහදන්න', 'எளிமையாக விளக்குக');
  String get govAiGuidingDisclaimer => _pick(
        'Reviewed public guidance · Not an official government decision.',
        'පොදු මඟපෙන්වීමක් පමණි · නිල රාජ්‍ය තීරණයක් නොවේ.',
        'பொது வழிகாட்டுதல் மட்டுமே · அதிகாரப்பூர்வ அரசு முடிவு அல்ல.',
      );
  String get govAiThinking => _pick(
      'Preparing guidance...', 'පිළිතුර සකසමින්...', 'பதிலைத் தயாரிக்கிறது...');
  String get govAiPrivacyBlockedLabel => _pick(
        'Privacy protection active',
        'පෞද්ගලිකත්ව ආරක්ෂාව සක්‍රියයි',
        'தனியுரிமை பாதுகாப்பு செயலில் உள்ளது',
      );
  String get govAiDemoAnswerBadge => _pick(
        'Demonstration information · Not an official government decision',
        'නිරූපණ තොරතුරු · නිල රාජ්‍ය තීරණයක් නොවේ',
        'செயல்விளக்கத் தகவல் · அதிகாரப்பூர்வ அரசு முடிவு அல்ல',
      );
  String get govAiSyntheticCitationBadge => _pick(
        'Synthetic demonstration source',
        'කෘත්‍රිම නිරූපණ මූලාශ්‍රය',
        'செயற்கைச் செயல்விளக்க ஆதாரம்',
      );
  String get lifeNavigatorTitle => _pick(
        'Life Navigator',
        'ජීවිත මඟපෙන්වන්නා',
        'வாழ்க்கை வழிகாட்டி',
      );
  String get lifeNavigatorHomeSubtitle => _pick(
        'Newborn, travel, or retirement? Get guided government service recommendations.',
        'නව උපතක්, විදේශ ගමන්, හෝ විශ්‍රාම ගැනීම? ඔබට අවශ්‍ය රාජ්‍ය සේවා සොයාගන්න.',
        'குழந்தை பிறப்பு, வெளிநாட்டுப் பயணம் அல்லது ஓய்வு? தேவையான அரசு சேவைகளைக் கண்டறியுங்கள்.',
      );
  String get lifeNavigatorHeroHeadline => _pick(
        'What is happening in your life?',
        'ඔබගේ ජීවිතයේ සිදුවන්නේ කුමක්ද?',
        'உங்கள் வாழ்க்கையில் என்ன நடக்கிறது?',
      );
  String get lifeNavigatorHeroBody => _pick(
        'Pick a life event or describe your situation to see recommended Sri Lankan services and documents.',
        'ජීවිත අවස්ථාවක් තෝරන්න හෝ විස්තර කර නිර්දේශිත ශ්‍රී ලංකා රාජ්‍ය සේවා සහ ලේඛන බලන්න.',
        'ஒரு வாழ்க்கை நிகழ்வைத் தேர்ந்தெடுக்கவும் அல்லது விவரிக்கவும்; பரிந்துரைக்கப்படும் இலங்கை அரசு சேவைகள் மற்றும் ஆவணங்களைப் பாருங்கள்.',
      );
  String get lifeNavigatorSimulatedBadge => _pick(
        'Simulated guidance · Backend Life Navigator API not connected',
        'ආදර්ශ මඟපෙන්වීම · සේවාදායක Life Navigator API සම්බන්ධ කර නොමැත',
        'மாதிரி வழிகாட்டல் · பின்தள Life Navigator API இணைக்கப்படவில்லை',
      );
  String get lifeNavigatorSelectEvent => _pick(
        'Select a life event',
        'ජීවිත අවස්ථාවක් තෝරන්න',
        'வாழ்க்கை நிகழ்வைத் தேர்ந்தெடுக்கவும்',
      );
  String get lifeNavigatorDescribePrompt => _pick(
        'Or describe your situation',
        'නැතහොත් ඔබේ තත්ත්වය විස්තර කරන්න',
        'அல்லது உங்கள் சூழ்நிலையை விவரிக்கவும்',
      );
  String get lifeNavigatorDescribeHint => _pick(
        'e.g. newborn baby, passport travel, retiring',
        'උදා: නව උපතක්, විදේශ ගමන්, විශ්‍රාම ගැනීම',
        'எ.கா: குழந்தை பிறப்பு, கடவுச்சீட்டு பயணம், ஓய்வு',
      );
  String get lifeNavigatorFindServices =>
      _pick('Find services', 'සේවා සොයන්න', 'சேவைகளைக் கண்டறி');
  String get lifeNavigatorQueryTooShort => _pick(
        'Please enter at least 2 characters.',
        'කරුණාකර අවම වශයෙන් අක්ෂර 2ක් ඇතුළත් කරන්න.',
        'குறைந்தது 2 எழுத்துகளை உள்ளிடவும்.',
      );
  String get lifeNavigatorQuestionsTitle =>
      _pick('Quick questions', 'ඉක්මන් ප්‍රශ්න', 'விரைவுக் கேள்விகள்');
  String get lifeNavigatorRecommendedTitle => _pick(
        'Recommended for you',
        'ඔබට නිර්දේශිත සේවා',
        'உங்களுக்கான பரிந்துரைகள்',
      );
  String get lifeNavigatorRequiredDocs =>
      _pick('Required documents', 'අවශ්‍ය ලේඛන', 'தேவையான ஆவணங்கள்');
  String get lifeNavigatorNextActions => _pick(
        'Recommended next steps',
        'ඊළඟ පියවර',
        'பரிந்துரைக்கப்பட்ட அடுத்த படிகள்',
      );
  String get lifeNavigatorOpenService => _pick(
        'Open service details',
        'සේවා විස්තර විවෘත කරන්න',
        'சேவை விவரங்களைத் திற',
      );
  String get lifeNavigatorEmptyTitle => _pick(
        'No matching life event found',
        'ගැළපෙන ජීවිත අවස්ථාවක් හමු නොවීය',
        'பொருந்தும் வாழ்க்கை நிகழ்வு கிடைக்கவில்லை',
      );
  String get lifeNavigatorEmptyBody => _pick(
        'Try selecting one of the life events above, or ask using words like birth, passport, or retirement.',
        'ඉහත ජීවිත අවස්ථාවක් තෝරන්න, නැතහොත් උපත, ගමන් බලපත්‍රය, හෝ විශ්‍රාම යන වචන භාවිතා කරන්න.',
        'மேலே உள்ள வாழ்க்கை நிகழ்வுகளில் ஒன்றைத் தேர்ந்தெடுக்கவும், அல்லது பிறப்பு, கடவுச்சீட்டு, ஓய்வு போன்ற சொற்களைப் பயன்படுத்தவும்.',
      );
  String get lifeNavigatorResetButton => _pick(
        'Show life events',
        'ජීවිත අවස්ථා පෙන්වන්න',
        'வாழ்க்கை நிகழ்வுகளைக் காட்டு',
      );
  String get lifeNavigatorStepsCount => _pick('steps', 'පියවර', 'படிகள்');
  String get lifeNavigatorDemoTag =>
      _pick('Simulated guide', 'ආදර්ශ මඟපෙන්වීම', 'மாதிரி வழிகாட்டி');
  String get lifeNavigatorBackLabel => _pick('Back', 'ආපසු', 'பின்');
  String get lifeNavigatorClearSearch => _pick('Clear', 'මකන්න', 'அழி');
  String get lifeNavigatorDocsConfirmNote => _pick(
        'Confirm the current document checklist with the responsible department in the service guide.',
        'සේවා විස්තර පිටුවෙන් සහ අදාළ දෙපාර්තමේන්තුවෙන් වත්මන් ලේඛන ලැයිස්තුව තහවුරු කරගන්න.',
        'சேவை வழிகாட்டியில் மற்றும் சம்பந்தப்பட்ட திணைக்களத்தில் தற்போதைய ஆவணப் பட்டியலை உறுதிப்படுத்தவும்.',
      );
  String get lifeNavigatorLoadError => _pick(
        'Unable to load life events right now.',
        'දැනට ජීවිත අවස්ථා පූරණය කළ නොහැක.',
        'தற்போது வாழ்க்கை நிகழ்வுகளை ஏற்ற முடியவில்லை.',
      );
  String get lifeNavigatorGuidanceError => _pick(
        'Unable to load service recommendations right now.',
        'දැනට නිර්දේශිත සේවා පූරණය කළ නොහැක.',
        'தற்போது பரிந்துரைக்கப்பட்ட சேவைகளை ஏற்ற முடியவில்லை.',
      );
  String get journeyPlannerTitle =>
      _pick('Journey Planner', 'ගමන් සැලසුම්කරු', 'பயணத் திட்டமிடல்');
  String get journeyPlannerPlanService => _pick(
        'Plan this service',
        'මෙම සේවාව සැලසුම් කරන්න',
        'இந்தச் சேவைக்கான திட்டத்தைப் பாருங்கள்',
      );
  String get journeyPlannerPreviewBadge => _pick(
        'Informational preview · Not saved · Nothing is submitted',
        'තොරතුරු පෙරදසුන · සුරැකෙන්නේ නැත · කිසිදු අයදුම්පතක් ඉදිරිපත් නොවේ',
        'தகவல் முன்னோட்டம் · சேமிக்கப்படாது · விண்ணப்பம் சமர்ப்பிக்கப்படாது',
      );
  String get journeyPlannerDemoBadge => _pick(
        'Prototype catalogue data · Confirm current details with the responsible department',
        'මූලාකෘති නාමාවලි දත්ත · වත්මන් විස්තර අදාළ දෙපාර්තමේන්තුවෙන් තහවුරු කරන්න',
        'முன்மாதிரி சேவைப் பட்டியல் தரவு · தற்போதைய விவரங்களைத் தொடர்புடைய திணைக்களத்தில் உறுதிப்படுத்தவும்',
      );
  String get journeyPlannerDisclaimer => _pick(
        'This preview is for information only. It does not confirm eligibility or submit an application.',
        'මෙම පෙරදසුන තොරතුරු සඳහා පමණි. එය සුදුසුකම් තහවුරු කිරීමක් හෝ අයදුම්පතක් ඉදිරිපත් කිරීමක් නොවේ.',
        'இந்த முன்னோட்டம் தகவலுக்காக மட்டுமே. இது தகுதியை உறுதிப்படுத்தவோ விண்ணப்பத்தைச் சமர்ப்பிக்கவோ இல்லை.',
      );
  String get journeyPlannerServiceId =>
      _pick('Service ID', 'සේවා හැඳුනුම් අංකය', 'சேவை அடையாள எண்');
  String get journeyPlannerSteps => _pick('Steps', 'පියවර', 'படிகள்');
  String get journeyPlannerStepLabel => _pick('Step', 'පියවර', 'படி');
  String get journeyPlannerDocuments =>
      _pick('Required documents', 'අවශ්‍ය ලේඛන', 'தேவையான ஆவணங்கள்');
  String get journeyPlannerNoSteps => _pick(
        'No steps are available in this preview.',
        'මෙම පෙරදසුනේ පියවර තොරතුරු නොමැත.',
        'இந்த முன்னோட்டத்தில் படிகள் எதுவும் இல்லை.',
      );
  String get journeyPlannerNoDocuments => _pick(
        'The catalogue does not provide a document list for this service. Confirm requirements with the responsible department.',
        'මෙම සේවාව සඳහා නාමාවලිය ලේඛන ලැයිස්තුවක් සපයන්නේ නැත. අවශ්‍යතා අදාළ දෙපාර්තමේන්තුවෙන් තහවුරු කරන්න.',
        'இந்தச் சேவைப் பட்டியலில் ஆவணப் பட்டியல் வழங்கப்படவில்லை. தேவைகளைத் தொடர்புடைய திணைக்களத்தில் உறுதிப்படுத்தவும்.',
      );
  String get journeyPlannerSource => _pick('Source and verification',
      'මූලාශ්‍රය සහ සත්‍යාපනය', 'ஆதாரம் மற்றும் சரிபார்ப்பு');
  String get journeyPlannerSourceVerified => _pick(
        'Source record marked verified',
        'මූලාශ්‍ර වාර්තාව තහවුරු කර ඇත',
        'ஆதாரப் பதிவு சரிபார்க்கப்பட்டதாகக் குறிக்கப்பட்டுள்ளது',
      );
  String get journeyPlannerSourceSyntheticDemo => _pick(
        'Source marked as synthetic demo',
        'මූලාශ්‍රය කෘත්‍රිම ආදර්ශයක් ලෙස සලකුණු කර ඇත',
        'ஆதாரம் செயற்கை மாதிரியாகக் குறிக்கப்பட்டுள்ளது',
      );
  String get journeyPlannerSourceUnverified => _pick(
        'Source record not verified',
        'මූලාශ්‍ර වාර්තාව තහවුරු කර නැත',
        'ஆதாரப் பதிவு சரிபார்க்கப்படவில்லை',
      );
  String get journeyPlannerSourceUnknown => _pick(
        'Verification status unavailable',
        'සත්‍යාපන තත්ත්වය ලබාගත නොහැක',
        'சரிபார்ப்பு நிலை கிடைக்கவில்லை',
      );
  String get journeyPlannerSourceStatusNote => _pick(
        'This describes the catalogue source only. It does not mean GovSavi is an official government channel or determine eligibility.',
        'මෙය නාමාවලි මූලාශ්‍රය පමණක් විස්තර කරයි. GovSavi නිල රාජ්‍ය නාලිකාවක් බව හෝ ඔබේ සුදුසුකම් තීරණය කරන බව මෙයින් අදහස් නොවේ.',
        'இது சேவைப் பட்டியல் ஆதாரத்தை மட்டுமே குறிக்கிறது. GovSavi அதிகாரப்பூர்வ அரசு சேனல் என்பதையோ உங்கள் தகுதியையோ இது தீர்மானிக்காது.',
      );
  String get journeyPlannerLastReviewed => _pick('Last reviewed',
      'අවසන් වරට සමාලෝචනය කළේ', 'கடைசியாக மதிப்பாய்வு செய்தது');
  String get journeyPlannerFallbackNotice => _pick(
        'Some catalogue information is shown in English because a translation is unavailable.',
        'පරිවර්තනයක් නොමැති නිසා සමහර නාමාවලි තොරතුරු ඉංග්‍රීසියෙන් පෙන්විය හැක.',
        'மொழிபெயர்ப்பு இல்லாததால் சில சேவைப் பட்டியல் தகவல்கள் ஆங்கிலத்தில் காட்டப்படலாம்.',
      );
  String get journeyPlannerUnavailableService => _pick(
        'A preview is not available for this service.',
        'මෙම සේවාව සඳහා පෙරදසුනක් නොමැත.',
        'இந்தச் சேவைக்கான முன்னோட்டம் கிடைக்கவில்லை.',
      );
  String get journeyPlannerLoadError => _pick(
        'Unable to load this journey preview. Please try again.',
        'මෙම ගමන් පෙරදසුන පූරණය කළ නොහැක. නැවත උත්සාහ කරන්න.',
        'இந்த பயண முன்னோட்டத்தை ஏற்ற முடியவில்லை. மீண்டும் முயற்சிக்கவும்.',
      );
  String get journeyPlannerInvalidRequest => _pick(
        'This service preview request is invalid. Check the selected service and try again.',
        'මෙම සේවා පෙරදසුන් ඉල්ලීම වලංගු නොවේ. තෝරාගත් සේවාව පරීක්ෂා කර නැවත උත්සාහ කරන්න.',
        'இந்தச் சேவை முன்னோட்டக் கோரிக்கை தவறானது. தேர்ந்தெடுத்த சேவையைச் சரிபார்த்து மீண்டும் முயற்சிக்கவும்.',
      );
  String get journeyPlannerServiceUnavailable => _pick(
        'The service catalogue is temporarily unavailable. Please try again.',
        'සේවා නාමාවලිය තාවකாலිකව ලබාගත නොහැක. නැවත උත්සාහ කරන්න.',
        'சேவைப் பட்டியல் தற்காலிகமாக கிடைக்கவில்லை. மீண்டும் முயற்சிக்கவும்.',
      );
  String get journeyPlannerPreviewOnly => _pick(
        'Preview only. This does not create or submit a government application.',
        'පෙරදසුනක් පමණි. මෙය රාජ්‍ය අයදුම්පතක් සාදන්නේ හෝ ඉදිරිපත් කරන්නේ නැත.',
        'முன்னோட்டம் மட்டுமே. இது அரசு விண்ணப்பத்தை உருவாக்கவோ சமர்ப்பிக்கவோ செய்யாது.',
      );
  String get journeyPlannerNoSources => _pick(
        'Source references are not available in this catalogue preview.',
        'මෙම නාමාවලි පෙරදසුනේ මූලාශ්‍ර යොමු නොමැත.',
        'இந்தச் சேவைப் பட்டியல் முன்னோட்டத்தில் ஆதாரக் குறிப்புகள் இல்லை.',
      );
  String get journeyPlannerReviewDue => _pick(
        'Review due',
        'නැවත සමාලෝචනය කළ යුතු දිනය',
        'மதிப்பாய்வு செய்ய வேண்டிய தேதி',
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
  String get profileSignedIn =>
      _pick('Signed in', 'පිවිසී ඇත', 'உள்நுழைந்துள்ளது');
  String get profileSignOut => _pick('Sign out', 'වරන්න', 'வெளியேறு');
  String get profileSimulatedIdentity => _pick(
        'Simulated Identity Assurance',
        'අනුවාද අනන්‍යතා තහවුරු කිරීම',
        'புனையப்பட்ட அடையாள உறுதிப்பாடு',
      );
  String get profileAccountSecurity => _pick(
        'Account Security & Privacy',
        'ගිණුම් ආරක්ෂාව සහ පෞද්ගලිකත්වය',
        'கணக்கு பாதுகாப்பு மற்றும் தனியுரிமை',
      );
  String get accountSecuritySignInRequired => _pick(
        'Sign in with a Firebase account to manage active sessions or request account deletion.',
        'සක්‍රීය සැසි කළමනාකරණය කිරීමට හෝ ගිණුම් මකාදැමීම ඉල්ලා සිටීමට Firebase ගිණුමක් සමඟ පිවිසෙන්න.',
        'செயலில் உள்ள அமர்வுகளை நிர்வகிக்க அல்லது கணக்கு நீக்கத்தை கோர Firebase கணக்குடன் உள்நுழையவும்.',
      );
  String get accountSecurityRevokeTitle => _pick('Revoke All Sessions',
      'සියලු සැසි අවලංගු කරන්න', 'அனைத்து அமர்வுகளையும் ரத்து செய்');
  String get accountSecurityRevokeBody => _pick(
        'Signs out all active devices by revoking Firebase refresh tokens.',
        'Firebase refresh tokens අවලංගු කර සක්‍රීය උපාංගවලින් වරන්න.',
        'Firebase refresh tokens-ஐ ரத்து செய்து அனைத்து இயக்க சாதனங்களிலிருந்தும் வெளியேற்றுகிறது.',
      );
  String get accountSecurityRevokeAction => _pick('Revoke all sessions',
      'සියලු සැසි අවලංගු කරන්න', 'அனைத்து அமர்வுகளையும் ரத்து செய்');
  String get accountSecurityDeleteTitle => _pick('Request Account Deletion',
      'ගිණුම් මකාදැමීම ඉල්ලන්න', 'கணக்கு நீக்கத்தை கோரு');
  String get accountSecurityDeleteBody => _pick(
        'Submits a deletion request and immediately restricts ordinary account access.',
        'මකාදැමීමේ ඉල්ලීම ඉදිරිපත් කර සාමාන්‍ය ගිණුම් ප්‍රවේශය වහාම සීමා කරයි.',
        'நீக்க கோரிக்கையை சமர்ப்பித்து சாதாரண கணக்கு அணுகலை உடனடியாக கட்டுப்படுத்துகிறது.',
      );
  String get accountSecurityDeleteConfirm => _pick(
      'Confirm account deletion request',
      'ගිණුම් මකාදැමීමේ ඉල්ලීම තහවුරු කරන්න',
      'கணக்கு நீக்கக் கோரிக்கையை உறுதிப்படுத்து');
  String get accountSecurityDeleteAction => _pick('Submit deletion request',
      'මකාදැමීමේ ඉල්ලීම යොමු කරන්න', 'நீக்கக் கோரிக்கையை சமர்ப்பி');
  String get accountSecurityRevokeRecent => _pick(
        'Recent authentication (within 5 minutes) is required to revoke sessions.',
        'සැසි අවලංගු කිරීමට මෑතකදී (මිනිත්තු 5 ඇතුළත) සත්‍යාපනය කිරීම අවශ්‍යයි.',
        'அமர்வுகளை ரத்து செய்ய சமீபத்திய அங்கீகாரம் (5 நிமிடங்களுக்குள்) தேவை.',
      );
  String get accountSecurityDeleteRecent => _pick(
        'Recent authentication (within 5 minutes) is required to request account deletion.',
        'ගිණුම් මකාදැමීම ඉල්ලීමට මෑතකදී (මිනිත්තු 5 ඇතුළත) සත්‍යාපනය කිරීම අවශ්‍යයි.',
        'கணக்கு நீக்கத்தை கோர சமீபத்திய அங்கீகாரம் (5 நிமிடங்களுக்குள்) தேவை.',
      );
  String accountSecurityReceipt(String receipt) => _pick(
        'Deletion requested · Receipt: $receipt',
        'මකාදැමීම ඉල්ලා ඇත · ලදුපත: $receipt',
        'நீக்கம் கோரப்பட்டது · ரசீது: $receipt',
      );
  String get identitySimulationOnly => _pick(
        'SIMULATION ONLY — Not authoritative government identity verification.',
        'අනුකරණය පමණි — මෙමඟින් රජයේ අධිකාරි අනන්‍යතා තහවුරුවක් ලබාදෙන්නේ නැත.',
        'புனையப்பட்ட சரிபார்ப்பு மட்டும் — அதிகாரப்பூர்வ அரசு அடையாள உறுதிப்பாடு அல்ல.',
      );
  String get identitySignInRequired => _pick(
        'Sign in with a Firebase account to inspect or simulate identity assurance. Guest mode cannot access protected account endpoints.',
        'අනන්‍යතා තහවුරු කිරීම පරීක්ෂා කිරීමට හෝ අනුකරණය කිරීමට Firebase ගිණුමක් සමඟ පිවිසෙන්න.',
        'அடையாள உறுதிப்பாட்டைப் பார்க்க அல்லது புனைய Firebase கணக்குடன் உள்நுழையவும்.',
      );
  String get identityCurrentState => _pick('Current Assurance State',
      'වත්මන් තහවුරුකරණ තත්ත්වය', 'தற்போதைய உறுதிப்பாட்டு நிலை');
  String get identityRefreshPrompt => _pick(
      'Tap Refresh to load server assurance status.',
      'සේවාදායක තත්ත්වය පූරණය කිරීමට Refresh තබන්න.',
      'சேவையக நிலையை ஏற்ற Refresh என்பதைத் தட்டவும்.');
  String get identityStateLabel => _pick('State', 'තත්ත්වය', 'நிலை');
  String identityAssuranceState(String value) => switch (value) {
        'unverified' =>
          _pick('Not verified', 'තහවුරු කර නැත', 'சரிபார்க்கப்படவில்லை'),
        'pending' => _pick('Pending', 'අපේක්ෂිතයි', 'நிலுவையில்'),
        'simulated_verified' => _pick('Simulated verified',
            'අනුකරණයෙන් තහවුරු විය', 'புனையப்பட்டு சரிபார்க்கப்பட்டது'),
        'rejected' =>
          _pick('Rejected', 'ප්‍රතික්ෂේප විය', 'நிராகரிக்கப்பட்டது'),
        'expired' => _pick('Expired', 'කල් ඉකුත් විය', 'காலாவதியானது'),
        'revoked' => _pick('Revoked', 'අවලංගු කර ඇත', 'ரத்து செய்யப்பட்டது'),
        'authoritatively_verified' => _pick('Officially verified',
            'නිල වශයෙන් තහවුරු විය', 'அதிகாரப்பூர்வமாக சரிபார்க்கப்பட்டது'),
        _ => _pick('Unknown', 'නොදනී', 'தெரியவில்லை'),
      };
  String identityEffectiveState(bool value) =>
      value ? _pick('Yes', 'ඔව්', 'ஆம்') : _pick('No', 'නැත', 'இல்லை');
  String identityOutcome(String value) => switch (value) {
        'simulated_verified' =>
          _pick('Simulated success', 'අනුකරණ සාර්ථකයි', 'புனையப்பட்ட வெற்றி'),
        'rejected' =>
          _pick('Rejected', 'ප්‍රතික්ෂේප විය', 'நிராகரிக்கப்பட்டது'),
        _ => _pick('Outcome unavailable', 'ප්‍රතිඵලය ලබාගත නොහැක',
            'முடிவு கிடைக்கவில்லை'),
      };
  String get identityLevelLabel => _pick('Level', 'මට්ටම', 'நிலை மட்டம்');
  String get identityEffectiveLabel => _pick('Effective', 'බලපාන', 'நடைமுறை');
  String get identityRefreshAction =>
      _pick('Refresh status', 'තත්ත්වය නැවුම් කරන්න', 'நிலையைப் புதுப்பி');
  String get identityConfirmation => _pick(
        'I understand this is a synthetic demonstration only and not real identity verification.',
        'මෙය කෘතිම අනුකරණයක් පමණක් බවත් සැබෑ අනන්‍යතා තහවුරුවක් නොවන බවත් මම තේරුම් ගනිමි.',
        'இது புனையப்பட்ட காட்சியாகவே உள்ளது; உண்மையான அடையாள சரிபார்ப்பு அல்ல என்பதை நான் புரிந்துகொள்கிறேன்.',
      );
  String get identityDemoSuccess => _pick(
      'Run Demo Success (demo_success_v1)',
      'දිනුම් අනුකරණය රඟන්න (demo_success_v1)',
      'புனையப்பட்ட வெற்றியை இயக்கு (demo_success_v1)');
  String get identityDemoRejection => _pick(
      'Run Demo Rejection (demo_rejection_v1)',
      'ප්‍රතික්ෂේප අනුකරණය රඟන්න (demo_rejection_v1)',
      'புனையப்பட்ட மறுப்பை இயக்கு (demo_rejection_v1)');
  String get identityLastOutcome => _pick('Last Simulation Outcome',
      'අවසන් අනුකරණ ප්‍රතිඵලය', 'கடைசி புனையப்பட்ட முடிவு');
  String get identityOperationId =>
      _pick('Operation ID', 'මෙහෙයුම් හැඳුනුම් අංකය', 'செயல் அடையாள எண்');
  String get identityRecentAuthenticationRequired => _pick(
        'Sign in again to run this simulation. Recent authentication is required.',
        'මෙම අනුකරණය ක්‍රියාත්මක කිරීමට නැවත පිවිසෙන්න. මෑතකදී සත්‍යාපනය කිරීම අවශ්‍යයි.',
        'இந்தச் செயல்முறையை இயக்க மீண்டும் உள்நுழையவும். அண்மைய அங்கீகாரம் தேவை.',
      );
  String get applicationBackendPending => _pick(
        'Application services are not connected yet.',
        'අයදුම්පත් සේවා තවම සම්බන්ධ කර නැත.',
        'விண்ணப்பச் சேவைகள் இன்னும் இணைக்கப்படவில்லை.',
      );

  String get applicationsTitle =>
      _pick('Applications', 'අයදුම්පත්', 'விண்ணப்பங்கள்');
  String get applicationDrafts =>
      _pick('Saved drafts', 'සුරැකි කෙටුම්පත්', 'சேமித்த வரைவுகள்');
  String get applicationTracking => _pick('Tracking', 'තත්ත්වය', 'கண்காணிப்பு');
  String get applicationJourneys =>
      _pick('Saved journeys', 'සුරැකි ගමන්', 'சேமித்த பயணங்கள்');
  String get applicationForm =>
      _pick('Application form', 'අයදුම්පත් පෝරමය', 'விண்ணப்பப் படிவம்');
  String get applicationDocuments => _pick('Document checklist',
      'ලේඛන පිරික්සුම් ලැයිස්තුව', 'ஆவணச் சரிபார்ப்புப் பட்டியல்');
  String get applicationReview => _pick('Review', 'සමාලෝචනය', 'மதிப்பாய்வு');
  String get applicationStart => _pick('Start a demonstration application',
      'නිරූපණ අයදුමක් අරඹන්න', 'விளக்க விண்ணப்பத்தைத் தொடங்கவும்');
  String get applicationSave =>
      _pick('Save draft', 'කෙටුම්පත සුරකින්න', 'வரைவைச் சேமிக்கவும்');
  String get applicationContinue => _pick('Continue', 'ඉදිරියට', 'தொடரவும்');
  String get applicationUseSample => _pick('Use synthetic sample',
      'කෘත්‍රිම නියැදිය භාවිතා කරන්න', 'செயற்கை மாதிரியைப் பயன்படுத்தவும்');
  String get applicationCorrectSample => _pick('Correct synthetic sample',
      'කෘත්‍රිම නියැදිය නිවැරදි කරන්න', 'செயற்கை மாதிரியைத் திருத்தவும்');
  String get applicationSampleCode =>
      _pick('Sample code', 'නියැදි කේතය', 'மாதிரி குறியீடு');
  String get applicationSampleDate =>
      _pick('Sample date', 'නියැදි දිනය', 'மாதிரி தேதி');
  String get applicationMarkReady => _pick('Mark as checked',
      'පරීක්ෂා කළ බව සලකුණු කරන්න', 'சரிபார்த்ததாகக் குறிக்கவும்');
  String get applicationMarkedReady =>
      _pick('Checked', 'පරීක්ෂා කර ඇත', 'சரிபார்க்கப்பட்டது');
  String get applicationRequired => _pick('Required', 'අවශ්‍යයි', 'தேவை');
  String get applicationMissing => _pick('Missing', 'අඩුයි', 'இல்லை');
  String get applicationReviewConfirm => _pick('Confirm this review',
      'මෙම සමාලෝචනය තහවුරු කරන්න', 'இந்த மதிப்பாய்வை உறுதிப்படுத்தவும்');
  String get applicationConfirmationText => _pick(
      'I checked these details and understand this is only a demonstration.',
      'මෙම තොරතුරු පරීක්ෂා කළ අතර මෙය නිරූපණයක් පමණක් බව මට වැටහේ.',
      'இந்த விவரங்களைச் சரிபார்த்தேன்; இது விளக்கம் மட்டுமே என்பதைப் புரிந்துகொள்கிறேன்.');
  String get applicationSubmit => _pick('Submit demonstration',
      'නිරූපණය ඉදිරිපත් කරන්න', 'விளக்கத்தைச் சமர்ப்பிக்கவும்');
  String get applicationSubmitted => _pick('Demonstration recorded',
      'නිරූපණය සටහන් විය', 'விளக்கம் பதிவு செய்யப்பட்டது');
  String get applicationReceipt => _pick('Receipt', 'ලදුපත', 'ரசீது');
  String get applicationReceiptDisclaimer => _pick(
      'This is a demonstration receipt. No government application or payment was made.',
      'මෙය නිරූපණ ලදුපතකි. රජයේ අයදුමක් හෝ ගෙවීමක් සිදු නොවීය.',
      'இது விளக்க ரசீது. அரசாங்க விண்ணப்பமோ கட்டணமோ செய்யப்படவில்லை.');
  String get applicationStatus => _pick('Status', 'තත්ත්වය', 'நிலை');
  String get applicationCancel => _pick('Cancel demonstration',
      'නිරූපණය අවලංගු කරන්න', 'விளக்கத்தை ரத்து செய்யவும்');
  String get applicationCancelConfirm => _pick(
      'Cancel this demonstration application?',
      'මෙම නිරූපණ අයදුම අවලංගු කරන්නද?',
      'இந்த விளக்க விண்ணப்பத்தை ரத்து செய்யவா?');
  String get applicationNotifications =>
      _pick('Notifications', 'දැනුම්දීම්', 'அறிவிப்புகள்');
  String get applicationPreferences => _pick(
      'Notification preferences', 'දැනුම්දීම් මනාප', 'அறிவிப்பு விருப்பங்கள்');
  String get applicationInAppNotifications => _pick(
      'In-app notifications', 'යෙදුම තුළ දැනුම්දීම්', 'செயலியில் அறிவிப்புகள்');
  String get applicationUpdates => _pick('Application updates',
      'අයදුම්පත් යාවත්කාලීන', 'விண்ணப்ப புதுப்பிப்புகள்');
  String get applicationWallet =>
      _pick('Demonstration wallet', 'නිරූපණ මුදල් පසුම්බිය', 'விளக்கப் பணப்பை');
  String get applicationWalletDisclaimer => _pick(
      'Not an official digital identity wallet. References and receipts are synthetic.',
      'නිල ඩිජිටල් අනන්‍යතා පසුම්බියක් නොවේ. යොමු සහ ලදුපත් කෘත්‍රිමය.',
      'இது அதிகாரப்பூர்வ டிஜிட்டல் அடையாளப் பணப்பை அல்ல. குறிப்புகளும் ரசீதுகளும் செயற்கையானவை.');
  String get applicationNoItems => _pick('Nothing to show yet.',
      'පෙන්වීමට කිසිවක් නැත.', 'இப்போது காட்ட எதுவும் இல்லை.');
  String get applicationNoDrafts => _pick(
      'Your saved drafts will appear here.',
      'ඔබ සුරකින කෙටුම්පත් මෙහි පෙන්වනු ඇත.',
      'சேமித்த வரைவுகள் இங்கே தோன்றும்.');
  String get applicationPendingSync => _pick(
      'Saved securely on this device. Waiting to sync.',
      'මෙම උපාංගයේ ආරක්ෂිතව සුරකින ලදී. සමමුහුර්ත කිරීමට රැඳී ඇත.',
      'இந்தச் சாதனத்தில் பாதுகாப்பாகச் சேமிக்கப்பட்டது. ஒத்திசைவுக்காகக் காத்திருக்கிறது.');
  String get applicationConflict => _pick(
      'This draft changed on the server. Review the latest version before continuing.',
      'සේවාදායකයේ මෙම කෙටුම්පත වෙනස් වී ඇත. ඉදිරියට යාමට පෙර නවතම අනුවාදය පරීක්ෂා කරන්න.',
      'சேவையகத்தில் இந்த வரைவு மாறியுள்ளது. தொடர்வதற்கு முன் சமீபத்திய பதிப்பைப் பார்க்கவும்.');
  String get applicationConflictConfirm => _pick(
      'Discard the queued offline changes and load the latest saved version?',
      'පෝලිමේ ඇති නොබැඳි වෙනස්කම් ඉවත් කර නවතම සුරැකි අනුවාදය පූරණය කරන්නද?',
      'நிலுவையிலுள்ள இணையமற்ற மாற்றங்களை நீக்கி சமீபத்திய சேமித்த பதிப்பை ஏற்றவா?');
  String get applicationReviewAnswers => _pick('Review your answers',
      'ඔබගේ පිළිතුරු පරීක්ෂා කරන්න', 'உங்கள் பதில்களைச் சரிபார்க்கவும்');
  String get applicationSyncNow =>
      _pick('Sync now', 'දැන් සමමුහුර්ත කරන්න', 'இப்போது ஒத்திசைக்கவும்');
  String get applicationDeleteDraft =>
      _pick('Delete draft', 'කෙටුම්පත මකන්න', 'வரைவை நீக்கவும்');
  String get applicationDeleteConfirm => _pick('Delete this saved draft?',
      'මෙම සුරැකි කෙටුම්පත මකන්නද?', 'இந்தச் சேமித்த வரைவை நீக்கவா?');
  String get applicationError => _pick(
      'We could not complete that action. Check your connection and try again.',
      'එම ක්‍රියාව සම්පූර්ණ කළ නොහැක. සම්බන්ධතාව පරීක්ෂා කර නැවත උත්සාහ කරන්න.',
      'அந்தச் செயலை முடிக்க முடியவில்லை. இணைப்பைச் சரிபார்த்து மீண்டும் முயற்சிக்கவும்.');
  String get applicationSignInRequired => _pick(
      'Sign in to save and manage your applications.',
      'අයදුම්පත් සුරැකීමට සහ කළමනාකරණය කිරීමට පිවිසෙන්න.',
      'விண்ணப்பங்களைச் சேமித்து நிர்வகிக்க உள்நுழையவும்.');
  String get applicationSaved =>
      _pick('Saved', 'සුරකින ලදී', 'சேமிக்கப்பட்டது');
  String get applicationReauthenticate => _pick(
      'Confirm your password to continue',
      'ඉදිරියට යාමට මුරපදය තහවුරු කරන්න',
      'தொடர கடவுச்சொல்லை உறுதிப்படுத்தவும்');
  String get servicesCategoryIdentityTravel =>
      _pick('Identity & Travel', 'අනන්‍යතාව සහ ගමන්', 'அடையாளம் & பயணம்');
  String get servicesCategoryCivilRegistration =>
      _pick('Civil Registration', 'සිවිල් ලියාපදිංචි කිරීම', 'சிவில் பதிவு');
  String get servicesCategoryTaxRevenue =>
      _pick('Tax & Revenue', 'බදු සහ ආදායම්', 'வரி & வருவாய்');
  String get servicesCategoryPensionsWelfare => _pick('Pensions & Welfare',
      'විශ්රාම වැටුප් සහ සුබසාධනය', 'ஓய்வூதியம் & நலத்திட்டம்');
  String get serverHealthChecking => _pick(
        'Checking backend connection...',
        'සේවාදායක සබඳතාව පරීක්ෂා කරමින්...',
        'சேவையக இணைப்பைச் சரிபார்க்கிறது...',
      );
  String get cancel => _pick('Cancel', 'අවලංගු කරන්න', 'ரத்து செய்யவும்');
  String get continueAction => _pick('Continue', 'ඉදිරියට', 'தொடரவும்');
  String get applicationExpired =>
      _pick('Expired', 'කල් ඉකුත් වී ඇත', 'காலாவதியானது');
  String get applicationUseLatest => _pick('Use latest version',
      'නවතම අනුවාදය භාවිතා කරන්න', 'சமீபத்திய பதிப்பைப் பயன்படுத்தவும்');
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

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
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
