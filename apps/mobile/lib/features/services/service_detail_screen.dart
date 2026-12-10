import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/services/catalog_models.dart';
import 'package:govsavi_mobile/features/services/catalog_repository.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

class ServiceDetailScreen extends ConsumerWidget {
  const ServiceDetailScreen({
    super.key,
    required this.serviceId,
  });

  final String serviceId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final detailAsync = ref.watch(serviceDetailProvider(serviceId));

    return Scaffold(
      appBar: AppBar(title: Text(l10n.servicesTitle)),
      body: detailAsync.when(
        loading: () => Center(child: Text(l10n.loading)),
        error: (error, _) => Center(
          child: Padding(
            padding: const EdgeInsets.all(AppConstants.pagePadding),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                GovSaviStatusBadge.error(label: l10n.offlineOrError),
                const SizedBox(height: AppConstants.spaceMd),
                OutlinedButton.icon(
                  onPressed: () =>
                      ref.invalidate(serviceDetailProvider(serviceId)),
                  icon: const Icon(Icons.refresh_rounded),
                  label: Text(l10n.retry),
                ),
              ],
            ),
          ),
        ),
        data: (detail) => _ServiceDetailBody(detail: detail),
      ),
    );
  }
}

class _ServiceDetailBody extends StatelessWidget {
  const _ServiceDetailBody({required this.detail});

  final ServiceDetail detail;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);

    return ListView(
      padding: const EdgeInsets.all(AppConstants.pagePadding),
      children: [
        if (detail.isDemo) ...[
          GovSaviStatusBadge.warning(label: l10n.serviceDetailDemoNotice),
          const SizedBox(height: AppConstants.spaceMd),
        ],
        if (detail.fallbackApplied) ...[
          GovSaviStatusBadge.warning(label: l10n.servicesFallbackNotice),
          const SizedBox(height: AppConstants.spaceMd),
        ],
        Text(detail.department.name, style: theme.textTheme.bodySmall),
        const SizedBox(height: 4),
        Text(detail.title, style: theme.textTheme.headlineMedium),
        const SizedBox(height: AppConstants.spaceSm),
        Text(detail.description, style: theme.textTheme.bodyLarge),
        if (detail.serviceId.trim().isNotEmpty) ...[
          const SizedBox(height: AppConstants.spaceMd),
          FilledButton.icon(
            onPressed: () => context.push(
              '/journey-planner/${Uri.encodeComponent(detail.serviceId)}',
            ),
            icon: const Icon(Icons.route_outlined),
            label: Text(l10n.journeyPlannerPlanService),
          ),
          const SizedBox(height: AppConstants.spaceSm),
          OutlinedButton.icon(
            onPressed: () => context.push(
              '/applications/new/${Uri.encodeComponent(detail.serviceId)}',
            ),
            icon: const Icon(Icons.edit_note_rounded),
            label: Text(l10n.applicationStart),
          ),
        ],
        const SizedBox(height: AppConstants.spaceLg),

        // Processing Time
        GovSaviCard(
          child: Row(
            children: [
              const Icon(Icons.schedule_rounded),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      l10n.serviceDetailProcessingTime,
                      style: theme.textTheme.labelMedium,
                    ),
                    const SizedBox(height: 2),
                    Text(detail.processingTime,
                        style: theme.textTheme.bodyMedium),
                  ],
                ),
              ),
            ],
          ),
        ),

        if (detail.eligibility.isNotEmpty) ...[
          const SizedBox(height: AppConstants.spaceLg),
          Text(
            l10n.serviceDetailEligibility,
            style: theme.textTheme.titleLarge,
          ),
          const SizedBox(height: AppConstants.spaceSm),
          GovSaviCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                for (final crit in detail.eligibility)
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 6),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Icon(Icons.check_circle_outline_rounded,
                            size: 20),
                        const SizedBox(width: 10),
                        Expanded(child: Text(crit.description)),
                      ],
                    ),
                  ),
              ],
            ),
          ),
        ],

        if (detail.requiredDocuments.isNotEmpty) ...[
          const SizedBox(height: AppConstants.spaceLg),
          Text(
            l10n.serviceDetailDocuments,
            style: theme.textTheme.titleLarge,
          ),
          const SizedBox(height: AppConstants.spaceSm),
          for (final doc in detail.requiredDocuments) ...[
            GovSaviCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child:
                            Text(doc.name, style: theme.textTheme.titleMedium),
                      ),
                      GovSaviStatusBadge.verified(
                        label: doc.isMandatory
                            ? l10n.serviceDetailMandatory
                            : l10n.serviceDetailOptional,
                      ),
                    ],
                  ),
                  if (doc.description != null) ...[
                    const SizedBox(height: 6),
                    Text(doc.description!, style: theme.textTheme.bodySmall),
                  ],
                ],
              ),
            ),
            const SizedBox(height: AppConstants.spaceSm),
          ],
        ],

        if (detail.applicationSteps.isNotEmpty) ...[
          const SizedBox(height: AppConstants.spaceMd),
          Text(
            l10n.serviceDetailSteps,
            style: theme.textTheme.titleLarge,
          ),
          const SizedBox(height: AppConstants.spaceSm),
          for (final step in detail.applicationSteps) ...[
            GovSaviCard(
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  CircleAvatar(
                    radius: 16,
                    child: Text('${step.stepNumber}'),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(step.title, style: theme.textTheme.titleMedium),
                        const SizedBox(height: 4),
                        Text(step.description,
                            style: theme.textTheme.bodySmall),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: AppConstants.spaceSm),
          ],
        ],

        const SizedBox(height: AppConstants.spaceMd),
        Text(l10n.serviceDetailFees, style: theme.textTheme.titleLarge),
        const SizedBox(height: AppConstants.spaceSm),
        GovSaviCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (detail.feeStructure.isFree)
                Text(l10n.servicesFree, style: theme.textTheme.titleMedium)
              else if (detail.feeStructure.fees.isEmpty)
                Text(
                  l10n.serviceDetailFeeStatus(
                    detail.feeStructure.verificationStatus,
                  ),
                  style: theme.textTheme.bodyMedium,
                )
              else
                for (final fee in detail.feeStructure.fees)
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 4),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Expanded(child: Text(fee.feeType)),
                        Text(
                          '${fee.currency} ${fee.amountLkr.toStringAsFixed(0)}',
                          style: theme.textTheme.titleMedium,
                        ),
                      ],
                    ),
                  ),
            ],
          ),
        ),

        const SizedBox(height: AppConstants.spaceLg),
        Text(l10n.serviceDetailSource, style: theme.textTheme.titleLarge),
        const SizedBox(height: AppConstants.spaceSm),
        GovSaviCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(detail.sourceMetadata.sourceName,
                  style: theme.textTheme.titleMedium),
              const SizedBox(height: 4),
              Text(
                l10n.serviceDetailSourceReviewSummary(
                  _localizedSourceStatus(
                    l10n,
                    detail.sourceMetadata.verificationStatus,
                  ),
                  detail.sourceMetadata.lastReviewedDate,
                ),
                style: theme.textTheme.bodySmall,
              ),
              const SizedBox(height: 8),
              Text(detail.sourceMetadata.disclaimer,
                  style: theme.textTheme.bodySmall),
            ],
          ),
        ),
        const SizedBox(height: AppConstants.spaceXl),
      ],
    );
  }

  String _localizedSourceStatus(AppLocalizations l10n, String status) {
    return switch (status) {
      'verified_official' => l10n.journeyPlannerSourceVerified,
      'synthetic_demo' => l10n.journeyPlannerSourceSyntheticDemo,
      'unverified' => l10n.journeyPlannerSourceUnverified,
      _ => l10n.journeyPlannerSourceUnknown,
    };
  }
}
