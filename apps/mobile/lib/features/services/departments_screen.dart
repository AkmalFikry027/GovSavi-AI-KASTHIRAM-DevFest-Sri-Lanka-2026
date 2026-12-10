import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/services/catalog_repository.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

class DepartmentsScreen extends ConsumerWidget {
  const DepartmentsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final deptsAsync = ref.watch(departmentsListProvider);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.servicesDepartments)),
      body: deptsAsync.when(
        loading: () => Center(child: Text(l10n.loading)),
        error: (_, __) => Center(
          child: Padding(
            padding: const EdgeInsets.all(AppConstants.pagePadding),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                GovSaviStatusBadge.error(label: l10n.offlineOrError),
                const SizedBox(height: AppConstants.spaceMd),
                OutlinedButton.icon(
                  onPressed: () => ref.invalidate(departmentsListProvider),
                  icon: const Icon(Icons.refresh_rounded),
                  label: Text(l10n.retry),
                ),
              ],
            ),
          ),
        ),
        data: (departments) {
          if (departments.isEmpty) {
            return Center(child: Text(l10n.servicesEmpty));
          }
          final isOfflineCopy = departments.first.isOfflineCopy;
          return ListView.separated(
            padding: const EdgeInsets.all(AppConstants.pagePadding),
            itemCount: departments.length + (isOfflineCopy ? 1 : 0),
            separatorBuilder: (_, __) =>
                const SizedBox(height: AppConstants.spaceSm),
            itemBuilder: (context, index) {
              if (isOfflineCopy && index == 0) {
                return GovSaviStatusBadge.warning(
                  label: l10n.servicesOfflineCache,
                );
              }
              final dept = departments[index - (isOfflineCopy ? 1 : 0)];
              return GovSaviCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        GovSaviStatusBadge.verified(label: dept.code),
                        const Spacer(),
                        Text(
                          dept.lastReviewedDate,
                          style: theme.textTheme.bodySmall,
                        ),
                      ],
                    ),
                    const SizedBox(height: AppConstants.spaceSm),
                    Text(dept.name, style: theme.textTheme.titleMedium),
                    const SizedBox(height: 4),
                    Text(dept.description, style: theme.textTheme.bodySmall),
                    if (dept.contactPhone != null) ...[
                      const SizedBox(height: AppConstants.spaceSm),
                      Row(
                        children: [
                          const Icon(Icons.call_outlined, size: 16),
                          const SizedBox(width: 6),
                          Text(dept.contactPhone!,
                              style: theme.textTheme.bodySmall),
                        ],
                      ),
                    ],
                    if (dept.officeAddress != null) ...[
                      const SizedBox(height: 4),
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Icon(Icons.location_on_outlined, size: 16),
                          const SizedBox(width: 6),
                          Expanded(
                            child: Text(
                              dept.officeAddress!,
                              style: theme.textTheme.bodySmall,
                            ),
                          ),
                        ],
                      ),
                    ],
                    const SizedBox(height: AppConstants.spaceSm),
                    TextButton.icon(
                      onPressed: () => context.push(
                        Uri(
                          path: '/services',
                          queryParameters: {'departmentId': dept.departmentId},
                        ).toString(),
                      ),
                      icon: const Icon(Icons.search_rounded),
                      label: Text(l10n.servicesBrowseDepartment),
                    ),
                  ],
                ),
              );
            },
          );
        },
      ),
    );
  }
}
