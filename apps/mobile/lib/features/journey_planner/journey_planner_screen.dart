import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/journey_planner/journey_models.dart';
import 'package:govsavi_mobile/features/journey_planner/journey_repository.dart';
import 'package:govsavi_mobile/features/applications/application_repository.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

class JourneyPlannerScreen extends ConsumerWidget {
  const JourneyPlannerScreen({
    super.key,
    required this.serviceId,
  });

  final String serviceId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final preview = ref.watch(journeyPreviewProvider(serviceId));

    return Scaffold(
      appBar: AppBar(title: Text(l10n.journeyPlannerTitle)),
      body: preview.when(
        loading: () => Center(child: Text(l10n.loading)),
        error: (error, _) => _JourneyErrorState(
          message: switch (error) {
            AppException(:final statusCode, :final code)
                when statusCode == 404 ||
                    code == ApiErrorCode.resourceNotFound =>
              l10n.journeyPlannerUnavailableService,
            AppException(:final statusCode, :final code)
                when statusCode == 422 || code == ApiErrorCode.invalidRequest =>
              l10n.journeyPlannerInvalidRequest,
            AppException(:final statusCode, :final code)
                when statusCode == 503 ||
                    code == ApiErrorCode.serviceUnavailable =>
              l10n.journeyPlannerServiceUnavailable,
            _ => l10n.journeyPlannerLoadError,
          },
          onRetry: () => ref.invalidate(journeyPreviewProvider(serviceId)),
        ),
        data: (value) => _JourneyPreviewBody(preview: value),
      ),
    );
  }
}

class _JourneyErrorState extends StatelessWidget {
  const _JourneyErrorState({
    required this.message,
    required this.onRetry,
  });

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(AppConstants.pagePadding),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            GovSaviStatusBadge.error(label: message),
            const SizedBox(height: AppConstants.spaceMd),
            OutlinedButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh_rounded),
              label: Text(l10n.retry),
            ),
          ],
        ),
      ),
    );
  }
}

class _JourneyPreviewBody extends ConsumerWidget {
  const _JourneyPreviewBody({required this.preview});

  final JourneyPreview preview;

  String _verificationLabel(
    AppLocalizations l10n,
    JourneySourceVerificationStatus status,
  ) {
    return switch (status) {
      JourneySourceVerificationStatus.verifiedOfficial =>
        l10n.journeyPlannerSourceVerified,
      JourneySourceVerificationStatus.syntheticDemo =>
        l10n.journeyPlannerSourceSyntheticDemo,
      JourneySourceVerificationStatus.unverified =>
        l10n.journeyPlannerSourceUnverified,
      JourneySourceVerificationStatus.unknown =>
        l10n.journeyPlannerSourceUnknown,
    };
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final sourceVerificationStatus = preview.provenance?.verificationStatus ??
        preview.service.verificationStatus;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(AppConstants.pagePadding),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (preview.isSyntheticDemo) ...[
            GovSaviStatusBadge.warning(label: l10n.journeyPlannerDemoBadge),
            const SizedBox(height: AppConstants.spaceMd),
          ],
          GovSaviCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  l10n.journeyPlannerPreviewBadge,
                  style: theme.textTheme.titleMedium,
                ),
                const SizedBox(height: AppConstants.spaceSm),
                Text(
                  preview.disclaimer.isNotEmpty
                      ? '${preview.disclaimer}\n${l10n.journeyPlannerDisclaimer}'
                      : l10n.journeyPlannerDisclaimer,
                  style: theme.textTheme.bodyMedium,
                ),
              ],
            ),
          ),
          const SizedBox(height: AppConstants.spaceLg),
          Text(
            preview.service.title,
            style: theme.textTheme.headlineSmall,
          ),
          const SizedBox(height: AppConstants.spaceXs),
          Text(
            preview.service.departmentName,
            style: theme.textTheme.bodyLarge,
          ),
          if (preview.service.description.isNotEmpty) ...[
            const SizedBox(height: AppConstants.spaceSm),
            Text(preview.service.description,
                style: theme.textTheme.bodyMedium),
          ],
          const SizedBox(height: AppConstants.spaceXs),
          Text(
            '${l10n.journeyPlannerServiceId}: ${preview.service.serviceId}',
            style: theme.textTheme.bodySmall,
          ),
          const SizedBox(height: AppConstants.spaceLg),
          Text(l10n.journeyPlannerSteps, style: theme.textTheme.titleLarge),
          const SizedBox(height: AppConstants.spaceSm),
          if (preview.steps.isEmpty ||
              preview.missingInformation
                  .contains(JourneyMissingInformation.applicationSteps))
            GovSaviCard(child: Text(l10n.journeyPlannerNoSteps))
          else
            for (final step in preview.steps) ...[
              Semantics(
                container: true,
                label:
                    '${l10n.journeyPlannerStepLabel} ${step.order}. ${step.title}. ${step.description}',
                child: ExcludeSemantics(
                  child: GovSaviCard(
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        CircleAvatar(
                          radius: 16,
                          child: Text('${step.order}'),
                        ),
                        const SizedBox(width: AppConstants.spaceMd),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                step.title,
                                style: theme.textTheme.titleMedium,
                              ),
                              const SizedBox(height: AppConstants.spaceXs),
                              Text(
                                step.description,
                                style: theme.textTheme.bodyMedium,
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
              const SizedBox(height: AppConstants.spaceSm),
            ],
          if (preview.fallbackApplied) ...[
            const SizedBox(height: AppConstants.spaceSm),
            GovSaviCard(child: Text(l10n.journeyPlannerFallbackNotice)),
          ],
          const SizedBox(height: AppConstants.spaceLg),
          Text(l10n.journeyPlannerDocuments, style: theme.textTheme.titleLarge),
          const SizedBox(height: AppConstants.spaceSm),
          if (preview.requiredDocuments.isEmpty ||
              preview.missingInformation
                  .contains(JourneyMissingInformation.requiredDocuments))
            GovSaviCard(child: Text(l10n.journeyPlannerNoDocuments))
          else
            for (final document in preview.requiredDocuments) ...[
              GovSaviCard(
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Icon(Icons.description_outlined),
                    const SizedBox(width: AppConstants.spaceMd),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            document.name.isNotEmpty
                                ? document.name
                                : document.documentId,
                            style: theme.textTheme.bodyLarge,
                          ),
                          if (document.description?.isNotEmpty == true) ...[
                            const SizedBox(height: AppConstants.spaceXs),
                            Text(document.description!),
                          ],
                          if (document.notes?.isNotEmpty == true) ...[
                            const SizedBox(height: AppConstants.spaceXs),
                            Text(document.notes!),
                          ],
                        ],
                      ),
                    ),
                    const SizedBox(width: AppConstants.spaceSm),
                    Text(
                      document.isMandatory
                          ? l10n.serviceDetailMandatory
                          : l10n.serviceDetailOptional,
                      style: theme.textTheme.labelMedium,
                    ),
                  ],
                ),
              ),
              const SizedBox(height: AppConstants.spaceSm),
            ],
          const SizedBox(height: AppConstants.spaceLg),
          Text(l10n.journeyPlannerSource, style: theme.textTheme.titleLarge),
          const SizedBox(height: AppConstants.spaceSm),
          GovSaviCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  preview.service.sourceName,
                  style: theme.textTheme.titleMedium,
                ),
                const SizedBox(height: AppConstants.spaceSm),
                if (sourceVerificationStatus ==
                    JourneySourceVerificationStatus.verifiedOfficial)
                  GovSaviStatusBadge.verified(
                    label: _verificationLabel(
                      l10n,
                      sourceVerificationStatus,
                    ),
                  )
                else
                  GovSaviStatusBadge.warning(
                    label: _verificationLabel(
                      l10n,
                      sourceVerificationStatus,
                    ),
                  ),
                const SizedBox(height: AppConstants.spaceSm),
                Text(
                  l10n.journeyPlannerSourceStatusNote,
                  style: theme.textTheme.bodySmall,
                ),
                if (preview.service.lastReviewedDate.isNotEmpty) ...[
                  const SizedBox(height: AppConstants.spaceSm),
                  Text(
                    '${l10n.journeyPlannerLastReviewed}: ${preview.service.lastReviewedDate}',
                    style: theme.textTheme.bodySmall,
                  ),
                ],
                if (preview.service.sourceUrl?.isNotEmpty == true) ...[
                  const SizedBox(height: AppConstants.spaceSm),
                  SelectableText(
                    preview.service.sourceUrl!,
                    style: theme.textTheme.bodySmall,
                  ),
                ],
                if (preview.provenance?.reviewDueDate != null) ...[
                  const SizedBox(height: AppConstants.spaceSm),
                  Text(
                    '${l10n.journeyPlannerReviewDue}: ${preview.provenance!.reviewDueDate}',
                    style: theme.textTheme.bodySmall,
                  ),
                ],
                if (preview.provenance?.sourceReferences.isNotEmpty ==
                    true) ...[
                  const SizedBox(height: AppConstants.spaceSm),
                  for (final reference in preview.provenance!.sourceReferences)
                    SelectableText('${reference.title} · ${reference.url}'),
                ],
                if (preview.missingInformation
                    .contains(JourneyMissingInformation.sourceReferences)) ...[
                  const SizedBox(height: AppConstants.spaceSm),
                  Text(l10n.journeyPlannerNoSources),
                ],
              ],
            ),
          ),
          const SizedBox(height: AppConstants.spaceMd),
          FilledButton.icon(
            onPressed: () async {
              if (!ref.read(authSessionProvider).isAuthenticated) {
                final destination =
                    '/journey-planner/${preview.service.serviceId}';
                context.go('/sign-in?from=${Uri.encodeComponent(destination)}');
                return;
              }
              try {
                await ref.read(applicationRepositoryProvider).saveJourney(
                      serviceId: preview.service.serviceId,
                      language: preview.selectedLanguage,
                    );
                ref.invalidate(savedJourneysProvider);
                if (context.mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(content: Text(l10n.applicationSaved)),
                  );
                }
              } catch (_) {
                if (context.mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(content: Text(l10n.applicationError)),
                  );
                }
              }
            },
            icon: const Icon(Icons.bookmark_add_outlined),
            label: Text(l10n.applicationJourneys),
          ),
          const SizedBox(height: AppConstants.spaceSm),
          OutlinedButton.icon(
            onPressed: () =>
                context.push('/applications/new/${preview.service.serviceId}'),
            icon: const Icon(Icons.edit_note_rounded),
            label: Text(l10n.applicationStart),
          ),
          const SizedBox(height: AppConstants.spaceXl),
        ],
      ),
    );
  }
}
