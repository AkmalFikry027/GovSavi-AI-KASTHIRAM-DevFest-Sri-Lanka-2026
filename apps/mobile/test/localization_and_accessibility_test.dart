import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

void main() {
  test('AppLocalizations returns English, Sinhala, and Tamil Unicode strings', () {
    final en = AppLocalizations(const Locale('en'));
    final si = AppLocalizations(const Locale('si'));
    final ta = AppLocalizations(const Locale('ta'));

    expect(en.servicesTitle, 'Government Services');
    expect(si.servicesTitle, 'රාජ්‍ය සේවා');
    expect(ta.servicesTitle, 'அரசாங்க சேவைகள்');
  });

  test('AccessibilitySettingsNotifier cycles languages and maps backend payload', () async {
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
}
