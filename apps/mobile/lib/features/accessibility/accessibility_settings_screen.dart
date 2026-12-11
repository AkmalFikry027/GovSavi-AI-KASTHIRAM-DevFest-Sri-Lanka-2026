import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

class AccessibilitySettingsScreen extends ConsumerWidget {
  const AccessibilitySettingsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final settings = ref.watch(accessibilitySettingsProvider);
    final notifier = ref.read(accessibilitySettingsProvider.notifier);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.accessibilityTitle)),
      body: ListView(
        padding: const EdgeInsets.all(AppConstants.pagePadding),
        children: [
          Text(
            l10n.languageLabel,
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: AppConstants.spaceSm),
          Wrap(
            spacing: AppConstants.spaceSm,
            runSpacing: AppConstants.spaceSm,
            children: [
              for (final lang in GovSaviLanguage.values)
                ChoiceChip(
                  label: Text(lang.nativeLabel),
                  selected: settings.language == lang,
                  onSelected: (_) => notifier.setLanguage(lang),
                ),
            ],
          ),
          const SizedBox(height: AppConstants.spaceLg),
          GovSaviCard(
            padding: EdgeInsets.zero,
            child: Column(
              children: [
                SwitchListTile(
                  title: Text(l10n.accessibilityLargerText),
                  value: settings.largerText,
                  onChanged: notifier.setLargerText,
                ),
                const Divider(height: 1),
                SwitchListTile(
                  title: Text(l10n.accessibilityHighContrast),
                  value: settings.highContrast,
                  onChanged: notifier.setHighContrast,
                ),
                const Divider(height: 1),
                SwitchListTile(
                  title: Text(l10n.accessibilityVoiceGuidance),
                  value: settings.voiceGuidance,
                  onChanged: notifier.setVoiceGuidance,
                ),
                const Divider(height: 1),
                SwitchListTile(
                  title: Text(l10n.accessibilityScreenReaderHints),
                  value: settings.screenReaderHints,
                  onChanged: notifier.setScreenReaderHints,
                ),
                const Divider(height: 1),
                SwitchListTile(
                  title: Text(l10n.accessibilityDarkMode),
                  value: settings.darkMode,
                  onChanged: notifier.setDarkMode,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
