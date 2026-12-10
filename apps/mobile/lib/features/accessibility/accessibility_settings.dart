import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Client-side accessibility & language preferences aligned with backend
/// `AccessibilityPreferences` (`backend/app/modules/users/models.py`).
@immutable
class AccessibilitySettingsState {
  const AccessibilitySettingsState({
    this.language = GovSaviLanguage.english,
    this.largerText = false,
    this.highContrast = false,
    this.voiceGuidance = false,
    this.screenReaderHints = false,
    this.darkMode = false,
  });

  final GovSaviLanguage language;
  final bool largerText;
  final bool highContrast;
  final bool voiceGuidance;
  final bool screenReaderHints;
  final bool darkMode;

  double get textScaleFactor => largerText ? 1.25 : 1.0;

  AccessibilitySettingsState copyWith({
    GovSaviLanguage? language,
    bool? largerText,
    bool? highContrast,
    bool? voiceGuidance,
    bool? screenReaderHints,
    bool? darkMode,
  }) {
    return AccessibilitySettingsState(
      language: language ?? this.language,
      largerText: largerText ?? this.largerText,
      highContrast: highContrast ?? this.highContrast,
      voiceGuidance: voiceGuidance ?? this.voiceGuidance,
      screenReaderHints: screenReaderHints ?? this.screenReaderHints,
      darkMode: darkMode ?? this.darkMode,
    );
  }

  /// Payload compatible with `PATCH /api/v1/accounts/me/profile` (`accessibility_preferences`).
  Map<String, dynamic> toBackendAccessibilityJson() {
    return {
      'larger_text': largerText,
      'high_contrast': highContrast,
      'voice_guidance': voiceGuidance,
      'screen_reader_hints': screenReaderHints,
    };
  }
}

class AccessibilitySettingsNotifier
    extends Notifier<AccessibilitySettingsState> {
  static const _keyLanguage = 'govsavi.pref.language';
  static const _keyLargerText = 'govsavi.pref.larger_text';
  static const _keyHighContrast = 'govsavi.pref.high_contrast';
  static const _keyVoiceGuidance = 'govsavi.pref.voice_guidance';
  static const _keyScreenReaderHints = 'govsavi.pref.screen_reader_hints';
  static const _keyDarkMode = 'govsavi.pref.dark_mode';

  @override
  AccessibilitySettingsState build() {
    _restoreFromStorage();
    return const AccessibilitySettingsState();
  }

  Future<void> _restoreFromStorage() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      state = AccessibilitySettingsState(
        language: GovSaviLanguage.fromCode(prefs.getString(_keyLanguage)),
        largerText: prefs.getBool(_keyLargerText) ?? false,
        highContrast: prefs.getBool(_keyHighContrast) ?? false,
        voiceGuidance: prefs.getBool(_keyVoiceGuidance) ?? false,
        screenReaderHints: prefs.getBool(_keyScreenReaderHints) ?? false,
        darkMode: prefs.getBool(_keyDarkMode) ?? false,
      );
    } catch (_) {
      // Keep default state in tests or if SharedPreferences is unavailable.
    }
  }

  Future<void> _persist(AccessibilitySettingsState next) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(_keyLanguage, next.language.code);
      await prefs.setBool(_keyLargerText, next.largerText);
      await prefs.setBool(_keyHighContrast, next.highContrast);
      await prefs.setBool(_keyVoiceGuidance, next.voiceGuidance);
      await prefs.setBool(_keyScreenReaderHints, next.screenReaderHints);
      await prefs.setBool(_keyDarkMode, next.darkMode);
    } catch (_) {
      // Non-fatal in headless test environments.
    }
  }

  Future<void> setLanguage(GovSaviLanguage language) async {
    state = state.copyWith(language: language);
    await _persist(state);
  }

  Future<void> cycleLanguage() async {
    const order = GovSaviLanguage.values;
    final nextIndex = (order.indexOf(state.language) + 1) % order.length;
    await setLanguage(order[nextIndex]);
  }

  Future<void> setLargerText(bool value) async {
    state = state.copyWith(largerText: value);
    await _persist(state);
  }

  Future<void> setHighContrast(bool value) async {
    state = state.copyWith(highContrast: value);
    await _persist(state);
  }

  Future<void> setVoiceGuidance(bool value) async {
    state = state.copyWith(voiceGuidance: value);
    await _persist(state);
  }

  Future<void> setScreenReaderHints(bool value) async {
    state = state.copyWith(screenReaderHints: value);
    await _persist(state);
  }

  Future<void> setDarkMode(bool value) async {
    state = state.copyWith(darkMode: value);
    await _persist(state);
  }
}

final accessibilitySettingsProvider =
    NotifierProvider<AccessibilitySettingsNotifier, AccessibilitySettingsState>(
  AccessibilitySettingsNotifier.new,
);
