import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/app/theme/govsavi_colors.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/services/catalog_repository.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final settings = ref.watch(accessibilitySettingsProvider);
    final healthAsync = ref.watch(backendHealthProvider);
    final popularAsync =
        ref.watch(servicesCatalogProvider(const ServiceQueryFilter()));

    return Scaffold(
      body: CustomScrollView(
        slivers: [
          SliverToBoxAdapter(
            child: Container(
              padding: const EdgeInsets.fromLTRB(
                AppConstants.pagePadding,
                48,
                AppConstants.pagePadding,
                24,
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
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          l10n.appTitle,
                          style: theme.textTheme.headlineLarge?.copyWith(
                            color: GovSaviColors.onPrimary,
                          ),
                        ),
                        ActionChip(
                          backgroundColor: GovSaviColors.primaryDark,
                          side: const BorderSide(
                            color: GovSaviColors.goldAccent,
                          ),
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
                      ],
                    ),
                    const SizedBox(height: AppConstants.spaceSm),
                    Text(
                      l10n.welcomeGreeting,
                      style: theme.textTheme.bodyMedium?.copyWith(
                        color: GovSaviColors.goldAccent,
                      ),
                    ),
                    const SizedBox(height: AppConstants.spaceMd),
                    healthAsync.when(
                      loading: () => GovSaviStatusBadge.warning(
                        label: l10n.serverHealthChecking,
                      ),
                      error: (_, __) => GovSaviStatusBadge.error(
                        label: l10n.serverHealthOffline,
                      ),
                      data: (health) => GovSaviStatusBadge.verified(
                        label:
                            '${l10n.serverHealthOnline} (v${health.version})',
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
          SliverPadding(
            padding: const EdgeInsets.fromLTRB(
              AppConstants.pagePadding,
              AppConstants.spaceLg,
              AppConstants.pagePadding,
              104,
            ),
            sliver: SliverList(
              delegate: SliverChildListDelegate([
                GovSaviCard(
                  borderColor: theme.colorScheme.outline,
                  onTap: () => context.push('/life-navigator'),
                  child: Row(
                    children: [
                      Container(
                        width: 48,
                        height: 48,
                        decoration: BoxDecoration(
                          color: GovSaviColors.primary,
                          borderRadius:
                              BorderRadius.circular(AppConstants.radiusMd),
                        ),
                        child: const Icon(
                          Icons.explore_outlined,
                          color: GovSaviColors.onPrimary,
                        ),
                      ),
                      const SizedBox(width: AppConstants.spaceMd),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              l10n.lifeNavigatorTitle,
                              style: theme.textTheme.titleMedium,
                            ),
                            const SizedBox(height: 2),
                            Text(
                              l10n.lifeNavigatorHomeSubtitle,
                              style: theme.textTheme.bodySmall,
                            ),
                          ],
                        ),
                      ),
                      const Icon(Icons.arrow_forward_rounded),
                    ],
                  ),
                ),
                const SizedBox(height: AppConstants.spaceLg),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      l10n.homeQuickCockpit,
                      style: theme.textTheme.titleLarge,
                    ),
                    TextButton(
                      onPressed: () => context.push('/accessibility'),
                      child: Text(l10n.accessibilityTitle),
                    ),
                  ],
                ),
                const SizedBox(height: AppConstants.spaceSm),
                GovSaviCard(
                  backgroundColor: GovSaviColors.tintLight,
                  borderColor: GovSaviColors.primary.withValues(alpha: 0.25),
                  onTap: () => context.go('/assistant'),
                  child: Row(
                    children: [
                      Container(
                        width: 48,
                        height: 48,
                        decoration: BoxDecoration(
                          color: GovSaviColors.primary,
                          borderRadius:
                              BorderRadius.circular(AppConstants.radiusMd),
                        ),
                        child: const Icon(
                          Icons.smart_toy_outlined,
                          color: GovSaviColors.onPrimary,
                        ),
                      ),
                      const SizedBox(width: AppConstants.spaceMd),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              l10n.homeAskGovAi,
                              style: theme.textTheme.titleMedium,
                            ),
                            const SizedBox(height: 2),
                            Text(
                              l10n.homeAskGovAiDesc,
                              style: theme.textTheme.bodySmall,
                            ),
                          ],
                        ),
                      ),
                      const Icon(Icons.arrow_forward_rounded),
                    ],
                  ),
                ),
                const SizedBox(height: AppConstants.spaceLg),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      l10n.homePopularServices,
                      style: theme.textTheme.titleLarge,
                    ),
                    TextButton(
                      onPressed: () => context.go('/services'),
                      child: Text(l10n.homeViewAll),
                    ),
                  ],
                ),
                const SizedBox(height: AppConstants.spaceSm),
                SizedBox(
                  height: 158,
                  child: popularAsync.when(
                    loading: () => Center(child: Text(l10n.loading)),
                    error: (_, __) => GovSaviCard(
                      onTap: () => ref.invalidate(
                        servicesCatalogProvider(const ServiceQueryFilter()),
                      ),
                      child: Center(
                        child: Text(
                          '${l10n.offlineOrError} (${l10n.retry})',
                          textAlign: TextAlign.center,
                        ),
                      ),
                    ),
                    data: (page) => ListView.separated(
                      scrollDirection: Axis.horizontal,
                      itemCount: page.items.length,
                      separatorBuilder: (_, __) =>
                          const SizedBox(width: AppConstants.spaceSm),
                      itemBuilder: (context, index) {
                        final item = page.items[index];
                        return SizedBox(
                          width: 220,
                          child: GovSaviCard(
                            onTap: () =>
                                context.push('/services/${item.serviceId}'),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Text(
                                  item.title,
                                  maxLines: 2,
                                  overflow: TextOverflow.ellipsis,
                                  style: theme.textTheme.titleMedium,
                                ),
                                Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      item.departmentName,
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: theme.textTheme.bodySmall,
                                    ),
                                    const SizedBox(height: 4),
                                    Text(
                                      item.isFree
                                          ? l10n.servicesFree
                                          : l10n.servicesFeeApplied,
                                      style:
                                          theme.textTheme.labelMedium?.copyWith(
                                        color: GovSaviColors.primary,
                                      ),
                                    ),
                                  ],
                                ),
                              ],
                            ),
                          ),
                        );
                      },
                    ),
                  ),
                ),
                const SizedBox(height: AppConstants.spaceLg),
                GovSaviCard(
                  borderColor: GovSaviColors.error.withValues(alpha: 0.3),
                  child: Row(
                    children: [
                      const CircleAvatar(
                        backgroundColor: GovSaviColors.error,
                        foregroundColor: GovSaviColors.onError,
                        child: Icon(Icons.emergency_outlined),
                      ),
                      const SizedBox(width: AppConstants.spaceMd),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              l10n.homeEmergencyTitle,
                              style: theme.textTheme.titleMedium,
                            ),
                            Text(
                              l10n.homeEmergencyNumbers,
                              style: theme.textTheme.bodySmall,
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ]),
            ),
          ),
        ],
      ),
    );
  }
}
