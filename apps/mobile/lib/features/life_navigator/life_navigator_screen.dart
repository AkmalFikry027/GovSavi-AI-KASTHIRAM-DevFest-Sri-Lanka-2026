import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/app/theme/govsavi_colors.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/life_navigator/life_navigator_controller.dart';
import 'package:govsavi_mobile/features/life_navigator/life_navigator_models.dart';
import 'package:govsavi_mobile/features/life_navigator/life_navigator_repository.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

/// Life Navigator screen aligned with
/// `design/ui-handover/stitch_govsavi_app/govsavi_life_navigator_1/code.html`.
class LifeNavigatorScreen extends ConsumerStatefulWidget {
  const LifeNavigatorScreen({super.key});

  @override
  ConsumerState<LifeNavigatorScreen> createState() =>
      _LifeNavigatorScreenState();
}

class _LifeNavigatorScreenState extends ConsumerState<LifeNavigatorScreen> {
  final TextEditingController _queryController = TextEditingController();
  bool _hasQueryText = false;

  @override
  void initState() {
    super.initState();
    _queryController.addListener(_onQueryChanged);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) {
        ref.read(lifeNavigatorProvider.notifier).loadInitial();
      }
    });
  }

  void _onQueryChanged() {
    final nextHasText = _queryController.text.isNotEmpty;
    if (nextHasText != _hasQueryText && mounted) {
      setState(() => _hasQueryText = nextHasText);
    }
  }

  @override
  void dispose() {
    _queryController.removeListener(_onQueryChanged);
    _queryController.dispose();
    super.dispose();
  }

  Future<void> _submitDescription() async {
    final query = _queryController.text.trim();
    if (query.isEmpty) {
      return;
    }
    if (query.runes.length < 2) {
      ScaffoldMessenger.of(context)
        ..hideCurrentSnackBar()
        ..showSnackBar(
          SnackBar(
            content: Text(
              AppLocalizations.of(context).lifeNavigatorQueryTooShort,
            ),
          ),
        );
      return;
    }
    await ref.read(lifeNavigatorProvider.notifier).detectFromDescription(query);
  }

  String _localizedError(AppLocalizations l10n, LifeNavigatorErrorKind kind) {
    return switch (kind) {
      LifeNavigatorErrorKind.offline => l10n.offlineOrError,
      LifeNavigatorErrorKind.loadEvents => l10n.lifeNavigatorLoadError,
      LifeNavigatorErrorKind.loadGuidance => l10n.lifeNavigatorGuidanceError,
      LifeNavigatorErrorKind.detect => l10n.lifeNavigatorGuidanceError,
      LifeNavigatorErrorKind.none => '',
    };
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final isDark = theme.brightness == Brightness.dark;
    final settings = ref.watch(accessibilitySettingsProvider);
    final navState = ref.watch(lifeNavigatorProvider);
    final repo = ref.watch(lifeNavigatorRepositoryProvider);

    ref.listen<GovSaviLanguage>(
      accessibilitySettingsProvider.select((s) => s.language),
      (previous, next) {
        if (previous != next) {
          ref.read(lifeNavigatorProvider.notifier).loadInitial();
        }
      },
    );

    final selectedEvent = navState.selectedEvent;
    final guidance = navState.guidance;
    final isBusy = navState.isLoadingEvents || navState.isLoadingGuidance;

    return Scaffold(
      body: CustomScrollView(
        slivers: [
          SliverToBoxAdapter(
            child: SizedBox(
              width: MediaQuery.of(context).size.width,
              child: _LifeNavigatorHeader(
                title: l10n.lifeNavigatorTitle,
                headline: l10n.lifeNavigatorHeroHeadline,
                body: l10n.lifeNavigatorHeroBody,
                backLabel: l10n.lifeNavigatorBackLabel,
                languageBadge: settings.language.shortBadge,
                languageLabel: l10n.languageLabel,
                isDark: isDark,
                onBack: () {
                  if (context.canPop()) {
                    context.pop();
                  } else {
                    context.go('/home');
                  }
                },
                onCycleLanguage: () => ref
                    .read(accessibilitySettingsProvider.notifier)
                    .cycleLanguage(),
              ),
            ),
          ),
          SliverPadding(
            padding: const EdgeInsets.all(AppConstants.pagePadding),
            sliver: SliverList(
              delegate: SliverChildListDelegate([
                if (!repo.isLiveBackend) ...[
                  GovSaviStatusBadge.warning(
                    label: l10n.lifeNavigatorSimulatedBadge,
                  ),
                  const SizedBox(height: AppConstants.spaceMd),
                ],
                _EventSelectorCard(
                  sectionTitle: l10n.lifeNavigatorSelectEvent,
                  events: navState.events,
                  selectedEventId: navState.selectedEventId,
                  isLoading: navState.isLoadingEvents,
                  loadingText: l10n.loading,
                  onSelectEvent: (eventId) {
                    _queryController.clear();
                    ref
                        .read(lifeNavigatorProvider.notifier)
                        .selectEvent(eventId);
                  },
                ),
                const SizedBox(height: AppConstants.spaceMd),
                _DescribeSituationCard(
                  title: l10n.lifeNavigatorDescribePrompt,
                  hintText: l10n.lifeNavigatorDescribeHint,
                  buttonLabel: l10n.lifeNavigatorFindServices,
                  clearLabel: l10n.lifeNavigatorClearSearch,
                  privacyReminder: l10n.govAiPrivacyReminder,
                  controller: _queryController,
                  hasText: _hasQueryText,
                  enabled: !isBusy,
                  onClear: _queryController.clear,
                  onSubmit: _submitDescription,
                ),
                if (selectedEvent != null &&
                    selectedEvent.clarificationQuestions.isNotEmpty) ...[
                  const SizedBox(height: AppConstants.spaceMd),
                  _ClarificationCard(
                    title: l10n.lifeNavigatorQuestionsTitle,
                    questions: selectedEvent.clarificationQuestions,
                    selectedAnswers: navState.clarificationAnswers,
                    onSelectOption: (questionId, optionId) {
                      ref
                          .read(lifeNavigatorProvider.notifier)
                          .answerClarification(questionId, optionId);
                    },
                  ),
                ],
                const SizedBox(height: AppConstants.spaceLg),
                if (isBusy)
                  GovSaviCard(
                    child: Row(
                      children: [
                        const SizedBox(
                          width: 22,
                          height: 22,
                          child: CircularProgressIndicator(strokeWidth: 2.5),
                        ),
                        const SizedBox(width: AppConstants.spaceMd),
                        Expanded(
                          child: Text(
                            l10n.loading,
                            style: theme.textTheme.bodyMedium,
                          ),
                        ),
                      ],
                    ),
                  )
                else if (navState.hasError)
                  GovSaviCard(
                    borderColor: GovSaviColors.error,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        GovSaviStatusBadge.error(
                          label: _localizedError(l10n, navState.errorKind),
                        ),
                        const SizedBox(height: AppConstants.spaceMd),
                        OutlinedButton.icon(
                          onPressed: () => ref
                              .read(lifeNavigatorProvider.notifier)
                              .retryLastAction(),
                          icon: const Icon(Icons.refresh_rounded),
                          label: Text(l10n.retry),
                        ),
                      ],
                    ),
                  )
                else if (guidance != null && guidance.privacyWarningTriggered)
                  GovSaviCard(
                    borderColor: GovSaviColors.error,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        GovSaviStatusBadge.error(
                          label: l10n.govAiPrivacyBlockedLabel,
                        ),
                        const SizedBox(height: AppConstants.spaceSm),
                        Text(
                          guidance.disclaimer,
                          style: theme.textTheme.bodyMedium,
                        ),
                      ],
                    ),
                  )
                else if (guidance != null &&
                    guidance.recommendedServices.isEmpty)
                  GovSaviCard(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          l10n.lifeNavigatorEmptyTitle,
                          style: theme.textTheme.titleMedium,
                        ),
                        const SizedBox(height: AppConstants.spaceSm),
                        Text(
                          l10n.lifeNavigatorEmptyBody,
                          style: theme.textTheme.bodySmall,
                        ),
                        const SizedBox(height: AppConstants.spaceMd),
                        OutlinedButton.icon(
                          onPressed: () {
                            _queryController.clear();
                            ref
                                .read(lifeNavigatorProvider.notifier)
                                .resetToDefaultEvents();
                          },
                          icon: const Icon(Icons.explore_outlined),
                          label: Text(l10n.lifeNavigatorResetButton),
                        ),
                        const SizedBox(height: AppConstants.spaceMd),
                        Text(
                          guidance.disclaimer,
                          style: theme.textTheme.bodySmall,
                        ),
                      ],
                    ),
                  )
                else if (guidance != null) ...[
                  Text(
                    l10n.lifeNavigatorRecommendedTitle,
                    style: theme.textTheme.titleLarge,
                  ),
                  const SizedBox(height: AppConstants.spaceSm),
                  for (final rec in guidance.recommendedServices) ...[
                    _RecommendationCard(
                      recommendation: rec,
                      l10n: l10n,
                      isDark: isDark,
                      onOpenService: () =>
                          context.push('/services/${rec.serviceId}'),
                    ),
                    const SizedBox(height: AppConstants.spaceMd),
                  ],
                  GovSaviCard(
                    child: Text(
                      guidance.disclaimer,
                      style: theme.textTheme.bodySmall,
                    ),
                  ),
                ],
                const SizedBox(height: AppConstants.spaceXl),
              ]),
            ),
          ),
        ],
      ),
    );
  }
}

class _LifeNavigatorHeader extends StatelessWidget {
  const _LifeNavigatorHeader({
    required this.title,
    required this.headline,
    required this.body,
    required this.backLabel,
    required this.languageBadge,
    required this.languageLabel,
    required this.isDark,
    required this.onBack,
    required this.onCycleLanguage,
  });

  final String title;
  final String headline;
  final String body;
  final String backLabel;
  final String languageBadge;
  final String languageLabel;
  final bool isDark;
  final VoidCallback onBack;
  final VoidCallback onCycleLanguage;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final headerBg = isDark ? GovSaviColors.darkSurface : GovSaviColors.primary;
    final headerFg =
        isDark ? GovSaviColors.darkOnSurface : GovSaviColors.onPrimary;
    final subFg =
        isDark ? GovSaviColors.darkOnSurfaceVariant : GovSaviColors.tintLight;
    final chipBg =
        isDark ? GovSaviColors.darkRaised : GovSaviColors.primaryDark;

    return LayoutBuilder(
      builder: (context, constraints) {
        final width = constraints.maxWidth.isFinite
            ? constraints.maxWidth
            : MediaQuery.of(context).size.width;
        return Container(
          width: width,
          padding: const EdgeInsets.fromLTRB(
            AppConstants.pagePadding,
            AppConstants.spaceMd,
            AppConstants.pagePadding,
            AppConstants.spaceLg,
          ),
          decoration: BoxDecoration(
            color: headerBg,
            borderRadius: const BorderRadius.vertical(
              bottom: Radius.circular(AppConstants.radiusXl),
            ),
          ),
          child: SafeArea(
            bottom: false,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    IconButton(
                      tooltip: backLabel,
                      constraints: const BoxConstraints(
                        minWidth: AppConstants.minTouchTarget,
                        minHeight: AppConstants.minTouchTarget,
                      ),
                      style: IconButton.styleFrom(backgroundColor: chipBg),
                      onPressed: onBack,
                      icon: Icon(Icons.arrow_back_rounded, color: headerFg),
                    ),
                    const SizedBox(width: AppConstants.spaceSm),
                    Expanded(
                      child: Text(
                        title,
                        style: theme.textTheme.titleMedium?.copyWith(
                          color: headerFg,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: AppConstants.spaceMd),
                Align(
                  alignment: Alignment.centerRight,
                  child: Semantics(
                    button: true,
                    label: languageLabel,
                    child: ActionChip(
                      backgroundColor: chipBg,
                      side: const BorderSide(color: GovSaviColors.goldAccent),
                      label: Text(
                        languageBadge,
                        style: TextStyle(
                          color: headerFg,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      onPressed: onCycleLanguage,
                    ),
                  ),
                ),
                const SizedBox(height: AppConstants.spaceSm),
                Text(
                  headline,
                  style:
                      theme.textTheme.headlineMedium?.copyWith(color: headerFg),
                ),
                const SizedBox(height: AppConstants.spaceXs),
                Text(
                  body,
                  style: theme.textTheme.bodySmall?.copyWith(color: subFg),
                ),
              ],
            ),
          ),
        );
      },
    );
  }
}

class _EventSelectorCard extends StatelessWidget {
  const _EventSelectorCard({
    required this.sectionTitle,
    required this.events,
    required this.selectedEventId,
    required this.isLoading,
    required this.loadingText,
    required this.onSelectEvent,
  });

  final String sectionTitle;
  final List<LifeEventModel> events;
  final String? selectedEventId;
  final bool isLoading;
  final String loadingText;
  final ValueChanged<String> onSelectEvent;

  IconData _iconForCategory(LifeEventCategory category) {
    return switch (category) {
      LifeEventCategory.civilRegistration => Icons.child_care_outlined,
      LifeEventCategory.identityAndTravel => Icons.flight_takeoff_rounded,
      LifeEventCategory.socialWelfare => Icons.elderly_outlined,
      LifeEventCategory.unknown => Icons.explore_outlined,
    };
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return GovSaviCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(sectionTitle, style: theme.textTheme.titleMedium),
          const SizedBox(height: AppConstants.spaceSm),
          if (isLoading && events.isEmpty)
            Text(loadingText, style: theme.textTheme.bodySmall)
          else
            Wrap(
              spacing: AppConstants.spaceSm,
              runSpacing: AppConstants.spaceSm,
              children: [
                for (final event in events)
                  ChoiceChip(
                    avatar: Icon(_iconForCategory(event.category), size: 18),
                    label: Text(event.title),
                    selected: selectedEventId == event.eventId,
                    onSelected: (_) => onSelectEvent(event.eventId),
                  ),
              ],
            ),
        ],
      ),
    );
  }
}

class _DescribeSituationCard extends StatelessWidget {
  const _DescribeSituationCard({
    required this.title,
    required this.hintText,
    required this.buttonLabel,
    required this.clearLabel,
    required this.privacyReminder,
    required this.controller,
    required this.hasText,
    required this.enabled,
    required this.onClear,
    required this.onSubmit,
  });

  final String title;
  final String hintText;
  final String buttonLabel;
  final String clearLabel;
  final String privacyReminder;
  final TextEditingController controller;
  final bool hasText;
  final bool enabled;
  final VoidCallback onClear;
  final VoidCallback onSubmit;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return GovSaviCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(title, style: theme.textTheme.titleMedium),
          const SizedBox(height: AppConstants.spaceSm),
          TextField(
            controller: controller,
            enabled: enabled,
            maxLength: 100,
            textInputAction: TextInputAction.search,
            onSubmitted: (_) => onSubmit(),
            decoration: InputDecoration(
              hintText: hintText,
              prefixIcon: const Icon(Icons.search_rounded),
              suffixIcon: hasText
                  ? IconButton(
                      tooltip: clearLabel,
                      constraints: const BoxConstraints(
                        minWidth: AppConstants.minTouchTarget,
                        minHeight: AppConstants.minTouchTarget,
                      ),
                      onPressed: onClear,
                      icon: const Icon(Icons.close_rounded),
                    )
                  : null,
            ),
          ),
          const SizedBox(height: AppConstants.spaceSm),
          Text(privacyReminder, style: theme.textTheme.bodySmall),
          const SizedBox(height: AppConstants.spaceSm),
          OutlinedButton.icon(
            onPressed: enabled ? onSubmit : null,
            icon: const Icon(Icons.travel_explore_rounded),
            label: Text(buttonLabel),
          ),
        ],
      ),
    );
  }
}

class _ClarificationCard extends StatelessWidget {
  const _ClarificationCard({
    required this.title,
    required this.questions,
    required this.selectedAnswers,
    required this.onSelectOption,
  });

  final String title;
  final List<LifeEventClarificationQuestion> questions;
  final Map<String, String> selectedAnswers;
  final void Function(String questionId, String optionId) onSelectOption;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return GovSaviCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.quiz_outlined, color: theme.colorScheme.primary),
              const SizedBox(width: AppConstants.spaceSm),
              Expanded(
                child: Text(title, style: theme.textTheme.titleMedium),
              ),
            ],
          ),
          const SizedBox(height: AppConstants.spaceSm),
          for (final q in questions) ...[
            Text(q.prompt, style: theme.textTheme.labelMedium),
            const SizedBox(height: AppConstants.spaceXs),
            Wrap(
              spacing: AppConstants.spaceSm,
              runSpacing: AppConstants.spaceSm,
              children: [
                for (final opt in q.options)
                  ChoiceChip(
                    label: Text(opt.label),
                    selected: selectedAnswers[q.questionId] == opt.optionId,
                    onSelected: (_) =>
                        onSelectOption(q.questionId, opt.optionId),
                  ),
              ],
            ),
            const SizedBox(height: AppConstants.spaceSm),
          ],
        ],
      ),
    );
  }
}

class _RecommendationCard extends StatelessWidget {
  const _RecommendationCard({
    required this.recommendation,
    required this.l10n,
    required this.isDark,
    required this.onOpenService,
  });

  final LifeNavigatorRecommendedService recommendation;
  final AppLocalizations l10n;
  final bool isDark;
  final VoidCallback onOpenService;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final highlightBg =
        isDark ? GovSaviColors.darkRaised : GovSaviColors.tintLight;

    return GovSaviCard(
      borderColor: theme.colorScheme.primary.withValues(alpha: 0.35),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (recommendation.departmentName.isNotEmpty)
            Text(
              recommendation.departmentName,
              style: theme.textTheme.bodySmall,
            ),
          const SizedBox(height: 2),
          Text(
            recommendation.title,
            style: theme.textTheme.titleMedium,
          ),
          const SizedBox(height: AppConstants.spaceSm),
          Wrap(
            spacing: AppConstants.spaceSm,
            runSpacing: AppConstants.spaceXs,
            children: [
              if (recommendation.isDemo)
                GovSaviStatusBadge.warning(label: l10n.lifeNavigatorDemoTag),
              switch (recommendation.verificationStatus) {
                'verified_official' => GovSaviStatusBadge.verified(
                    label: l10n.journeyPlannerSourceVerified,
                  ),
                'synthetic_demo' => GovSaviStatusBadge.warning(
                    label: l10n.journeyPlannerSourceSyntheticDemo,
                  ),
                _ => GovSaviStatusBadge.warning(
                    label: l10n.journeyPlannerSourceUnverified,
                  ),
              },
              if (recommendation.applicationStepCount > 0)
                GovSaviStatusBadge.verified(
                  label:
                      '${recommendation.applicationStepCount} ${l10n.lifeNavigatorStepsCount}',
                ),
            ],
          ),
          const SizedBox(height: AppConstants.spaceSm),
          Text(recommendation.description, style: theme.textTheme.bodySmall),
          if (recommendation.whyRelevant.isNotEmpty) ...[
            const SizedBox(height: AppConstants.spaceSm),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(AppConstants.spaceSm),
              decoration: BoxDecoration(
                color: highlightBg,
                borderRadius: BorderRadius.circular(AppConstants.radiusMd),
              ),
              child: Text(
                recommendation.whyRelevant,
                style: theme.textTheme.bodySmall?.copyWith(
                  color: theme.colorScheme.onSurface,
                ),
              ),
            ),
          ],
          const SizedBox(height: AppConstants.spaceMd),
          Text(
            l10n.lifeNavigatorRequiredDocs,
            style: theme.textTheme.labelMedium,
          ),
          const SizedBox(height: AppConstants.spaceXs),
          if (recommendation.requiredDocuments.isEmpty)
            Text(
              l10n.lifeNavigatorDocsConfirmNote,
              style: theme.textTheme.bodySmall,
            )
          else
            for (final doc in recommendation.requiredDocuments)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 2),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Icon(Icons.description_outlined, size: 18),
                    const SizedBox(width: AppConstants.spaceSm),
                    Expanded(
                      child: Text(doc.name, style: theme.textTheme.bodySmall),
                    ),
                  ],
                ),
              ),
          if (recommendation.nextActions.isNotEmpty) ...[
            const SizedBox(height: AppConstants.spaceMd),
            Text(
              l10n.lifeNavigatorNextActions,
              style: theme.textTheme.labelMedium,
            ),
            const SizedBox(height: AppConstants.spaceXs),
            for (final action in recommendation.nextActions)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 2),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Icon(Icons.check_circle_outline_rounded, size: 18),
                    const SizedBox(width: AppConstants.spaceSm),
                    Expanded(
                      child: Text(action, style: theme.textTheme.bodySmall),
                    ),
                  ],
                ),
              ),
          ],
          const SizedBox(height: AppConstants.spaceMd),
          SizedBox(
            width: double.infinity,
            child: ElevatedButton.icon(
              onPressed: onOpenService,
              icon: const Icon(Icons.arrow_forward_rounded),
              label: Text(l10n.lifeNavigatorOpenService),
            ),
          ),
        ],
      ),
    );
  }
}
