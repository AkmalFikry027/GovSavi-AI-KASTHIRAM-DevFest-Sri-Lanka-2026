import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/app/theme/govsavi_colors.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/applications/application_models.dart';
import 'package:govsavi_mobile/features/applications/application_repository.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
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
    final session = ref.watch(authSessionProvider);
    final accountAsync =
        session.isAuthenticated ? ref.watch(citizenAccountProvider) : null;
    final journeysAsync =
        session.isAuthenticated ? ref.watch(savedJourneysProvider) : null;
    final draftsAsync =
        session.isAuthenticated ? ref.watch(applicationDraftsProvider) : null;
    final trackingAsync =
        session.isAuthenticated ? ref.watch(trackingProvider) : null;
    final displayName =
        accountAsync?.asData?.value.profile?.preferredDisplayName ??
            session.displayName;
    final language = settings.language.code;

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
                    Wrap(
                      alignment: WrapAlignment.spaceBetween,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      spacing: AppConstants.spaceSm,
                      runSpacing: AppConstants.spaceXs,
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
                    if (displayName != null &&
                        displayName.trim().isNotEmpty) ...[
                      const SizedBox(height: AppConstants.spaceXs),
                      Text(
                        l10n.homeGreetingForName(displayName.trim()),
                        style: theme.textTheme.titleLarge?.copyWith(
                          color: GovSaviColors.onPrimary,
                        ),
                      ),
                    ],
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
                TextField(
                  textInputAction: TextInputAction.search,
                  onSubmitted: (query) {
                    final value = query.trim();
                    if (value.isEmpty) return;
                    context.go(
                      Uri(
                        path: '/services',
                        queryParameters: {'q': value},
                      ).toString(),
                    );
                  },
                  decoration: InputDecoration(
                    hintText: l10n.homeSearchServices,
                    prefixIcon: const Icon(Icons.search_rounded),
                  ),
                ),
                const SizedBox(height: AppConstants.spaceMd),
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
                Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  spacing: AppConstants.spaceSm,
                  runSpacing: AppConstants.spaceXs,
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
                Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  spacing: AppConstants.spaceSm,
                  runSpacing: AppConstants.spaceXs,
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
                if (session.isAuthenticated) ...[
                  _SavedJourneysSection(
                    journeys: journeysAsync!,
                    onRetry: () => ref.invalidate(savedJourneysProvider),
                  ),
                  const SizedBox(height: AppConstants.spaceLg),
                  _RecentActivitySection(
                    drafts: draftsAsync!,
                    tracking: trackingAsync!,
                    language: language,
                    onRetry: () {
                      ref.invalidate(applicationDraftsProvider);
                      ref.invalidate(trackingProvider);
                    },
                  ),
                ] else
                  GovSaviCard(
                    onTap: () => context.push('/sign-in'),
                    child: Row(
                      children: [
                        const Icon(Icons.lock_outline_rounded),
                        const SizedBox(width: AppConstants.spaceMd),
                        Expanded(child: Text(l10n.homeSignInForPersonalized)),
                        const Icon(Icons.chevron_right_rounded),
                      ],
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

class _SavedJourneysSection extends StatelessWidget {
  const _SavedJourneysSection({
    required this.journeys,
    required this.onRetry,
  });

  final AsyncValue<List<SavedJourneyModel>> journeys;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(l10n.homeSavedJourneys,
            style: Theme.of(context).textTheme.titleLarge),
        const SizedBox(height: AppConstants.spaceSm),
        journeys.when(
          loading: () => Center(child: Text(l10n.loading)),
          error: (_, __) => TextButton.icon(
            onPressed: onRetry,
            icon: const Icon(Icons.refresh_rounded),
            label: Text(l10n.retry),
          ),
          data: (items) => items.isEmpty
              ? Text(l10n.homeNoSavedJourneys)
              : Column(
                  children: [
                    for (final journey in items.take(3))
                      Padding(
                        padding: const EdgeInsets.only(
                          bottom: AppConstants.spaceSm,
                        ),
                        child: GovSaviCard(
                          onTap: () =>
                              context.push('/journeys/saved/${journey.id}'),
                          child: Row(
                            children: [
                              const Icon(Icons.route_outlined),
                              const SizedBox(width: AppConstants.spaceMd),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      _journeyTitle(journey, l10n),
                                      style: Theme.of(context)
                                          .textTheme
                                          .titleMedium,
                                    ),
                                    Text(
                                      journey.status,
                                      style:
                                          Theme.of(context).textTheme.bodySmall,
                                    ),
                                  ],
                                ),
                              ),
                              const Icon(Icons.chevron_right_rounded),
                            ],
                          ),
                        ),
                      ),
                  ],
                ),
        ),
      ],
    );
  }

  String _journeyTitle(SavedJourneyModel journey, AppLocalizations l10n) {
    final service = journey.preview['service'];
    if (service is Map<String, dynamic> &&
        service['title'] is String &&
        (service['title'] as String).trim().isNotEmpty) {
      return service['title'] as String;
    }
    return l10n.applicationJourneys;
  }
}

class _RecentActivitySection extends StatelessWidget {
  const _RecentActivitySection({
    required this.drafts,
    required this.tracking,
    required this.language,
    required this.onRetry,
  });

  final AsyncValue<List<ApplicationDraftModel>> drafts;
  final AsyncValue<List<TrackingItemModel>> tracking;
  final String language;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final activity = <_HomeActivity>[
      for (final draft
          in drafts.asData?.value ?? const <ApplicationDraftModel>[])
        _HomeActivity(
          title: l10n.applicationDrafts,
          status: draft.status,
          occurredAt: draft.updatedAt ?? draft.createdAt,
          route: '/applications/draft/${draft.id}',
        ),
      for (final submission
          in tracking.asData?.value ?? const <TrackingItemModel>[])
        _HomeActivity(
          title: submission.receipt.label,
          status: submission.receipt.status,
          occurredAt:
              submission.receipt.updatedAt ?? submission.receipt.createdAt,
          route: '/applications/receipt/${submission.receipt.draftId}',
        ),
    ]..sort((left, right) {
        final leftDate = left.occurredAt;
        final rightDate = right.occurredAt;
        if (leftDate == null) return 1;
        if (rightDate == null) return -1;
        return rightDate.compareTo(leftDate);
      });

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          spacing: AppConstants.spaceSm,
          runSpacing: AppConstants.spaceXs,
          children: [
            Text(l10n.homeRecentActivity,
                style: Theme.of(context).textTheme.titleLarge),
            if (activity.isNotEmpty)
              TextButton(
                onPressed: () => context.go('/activity'),
                child: Text(l10n.homeViewAll),
              ),
          ],
        ),
        if (drafts.isLoading || tracking.isLoading)
          Center(child: Text(l10n.loading)),
        if (drafts.hasError || tracking.hasError)
          TextButton.icon(
            onPressed: onRetry,
            icon: const Icon(Icons.refresh_rounded),
            label: Text(l10n.retry),
          ),
        if (!drafts.isLoading &&
            !tracking.isLoading &&
            activity.isEmpty &&
            !drafts.hasError &&
            !tracking.hasError)
          Text(l10n.homeNoRecentActivity)
        else
          for (final item in activity.take(3))
            Padding(
              padding: const EdgeInsets.only(bottom: AppConstants.spaceSm),
              child: GovSaviCard(
                onTap: () => context.push(item.route),
                child: Row(
                  children: [
                    const Icon(Icons.history_rounded),
                    const SizedBox(width: AppConstants.spaceMd),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(item.title,
                              style: Theme.of(context).textTheme.titleMedium),
                          Text(
                            [
                              '${l10n.applicationStatus}: ${item.status}',
                              if (item.occurredAt != null)
                                DateFormat.yMMMd(language)
                                    .format(item.occurredAt!.toLocal()),
                            ].join(' · '),
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ],
                      ),
                    ),
                    const Icon(Icons.chevron_right_rounded),
                  ],
                ),
              ),
            ),
      ],
    );
  }
}

class _HomeActivity {
  const _HomeActivity({
    required this.title,
    required this.status,
    required this.occurredAt,
    required this.route,
  });

  final String title;
  final String status;
  final DateTime? occurredAt;
  final String route;
}
