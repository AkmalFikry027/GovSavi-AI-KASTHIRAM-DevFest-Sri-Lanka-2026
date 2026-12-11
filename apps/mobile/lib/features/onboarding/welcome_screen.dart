import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/app/theme/govsavi_colors.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

class WelcomeScreen extends ConsumerWidget {
  const WelcomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final settings = ref.watch(accessibilitySettingsProvider);
    final sessionExpired = ref.watch(authSessionProvider).sessionExpired;

    return Scaffold(
      body: Column(
        children: [
          Container(
            width: double.infinity,
            padding: const EdgeInsets.fromLTRB(
              AppConstants.pagePadding,
              56,
              AppConstants.pagePadding,
              28,
            ),
            decoration: const BoxDecoration(
              color: GovSaviColors.primary,
              borderRadius: BorderRadius.vertical(
                bottom: Radius.circular(AppConstants.radiusXl),
              ),
            ),
            child: SafeArea(
              bottom: false,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Wrap(
                    alignment: WrapAlignment.spaceBetween,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    spacing: AppConstants.spaceSm,
                    runSpacing: AppConstants.spaceXs,
                    children: [
                      Text(
                        l10n.appTitle,
                        style:
                            Theme.of(context).textTheme.displayLarge?.copyWith(
                                  color: GovSaviColors.onPrimary,
                                ),
                      ),
                      Semantics(
                        button: true,
                        label: l10n.languageLabel,
                        child: ActionChip(
                          backgroundColor: GovSaviColors.primaryDark,
                          side:
                              const BorderSide(color: GovSaviColors.goldAccent),
                          label: Text(
                            settings.language.shortBadge,
                            style: const TextStyle(
                              color: GovSaviColors.onPrimary,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          onPressed: () {
                            ref
                                .read(accessibilitySettingsProvider.notifier)
                                .cycleLanguage();
                          },
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: AppConstants.spaceMd),
                  Text(
                    l10n.welcomeGreeting,
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                          color: GovSaviColors.goldAccent,
                        ),
                  ),
                  const SizedBox(height: AppConstants.spaceSm),
                  Text(
                    l10n.welcomeSubtitle,
                    style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                          color: GovSaviColors.onPrimary,
                        ),
                  ),
                ],
              ),
            ),
          ),
          Expanded(
            child: LayoutBuilder(
              builder: (context, constraints) => SingleChildScrollView(
                child: ConstrainedBox(
                  constraints: BoxConstraints(minHeight: constraints.maxHeight),
                  child: IntrinsicHeight(
                    child: Padding(
                      padding: const EdgeInsets.all(AppConstants.pagePadding),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          const SizedBox(height: AppConstants.spaceMd),
                          if (sessionExpired) ...[
                            GovSaviStatusBadge.warning(
                              label: l10n.authSessionExpired,
                            ),
                            const SizedBox(height: AppConstants.spaceMd),
                          ],
                          Wrap(
                            spacing: AppConstants.spaceSm,
                            runSpacing: AppConstants.spaceSm,
                            children: [
                              for (final lang in GovSaviLanguage.values)
                                ChoiceChip(
                                  label: Text(lang.nativeLabel),
                                  selected: settings.language == lang,
                                  onSelected: (_) {
                                    ref
                                        .read(accessibilitySettingsProvider
                                            .notifier)
                                        .setLanguage(lang);
                                  },
                                ),
                            ],
                          ),
                          const Spacer(),
                          GovSaviPrimaryButton(
                            label: l10n.continueAsGuest,
                            icon: Icons.explore_outlined,
                            onPressed: () {
                              ref
                                  .read(authSessionProvider.notifier)
                                  .continueAsGuest();
                              context.go('/home');
                            },
                          ),
                          const SizedBox(height: AppConstants.spaceMd),
                          OutlinedButton.icon(
                            onPressed: () => context.push('/sign-in'),
                            icon: const Icon(Icons.login_rounded),
                            label: Text(l10n.signIn),
                          ),
                          const SizedBox(height: AppConstants.spaceSm),
                          TextButton.icon(
                            onPressed: () => context.push('/accessibility'),
                            icon: const Icon(Icons.accessibility_new_rounded),
                            label: Text(l10n.accessibilityTitle),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
