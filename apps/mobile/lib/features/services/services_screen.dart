import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/services/catalog_models.dart';
import 'package:govsavi_mobile/features/services/catalog_repository.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

class ServicesScreen extends ConsumerStatefulWidget {
  const ServicesScreen({super.key});

  @override
  ConsumerState<ServicesScreen> createState() => _ServicesScreenState();
}

class _ServicesScreenState extends ConsumerState<ServicesScreen> {
  final _searchController = TextEditingController();
  String _query = '';
  String? _selectedCategory;

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final categories = <({String? id, String label})>[
      (id: null, label: l10n.servicesAllCategories),
      (id: 'identity_and_travel', label: l10n.servicesCategoryIdentityTravel),
      (id: 'civil_registration', label: l10n.servicesCategoryCivilRegistration),
      (id: 'tax_and_revenue', label: l10n.servicesCategoryTaxRevenue),
      (
        id: 'social_welfare_and_pensions',
        label: l10n.servicesCategoryPensionsWelfare
      ),
    ];
    final filter = ServiceQueryFilter(
      query: _query,
      category: _selectedCategory,
    );
    final servicesAsync = ref.watch(servicesCatalogProvider(filter));

    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.servicesTitle),
        actions: [
          IconButton(
            tooltip: l10n.servicesDepartments,
            onPressed: () => context.push('/departments'),
            icon: const Icon(Icons.account_balance_outlined),
          ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(
              AppConstants.pagePadding,
              AppConstants.spaceMd,
              AppConstants.pagePadding,
              AppConstants.spaceSm,
            ),
            child: TextField(
              controller: _searchController,
              textInputAction: TextInputAction.search,
              decoration: InputDecoration(
                hintText: l10n.servicesSearchHint,
                prefixIcon: const Icon(Icons.search_rounded),
                suffixIcon: _query.isNotEmpty
                    ? IconButton(
                        tooltip: 'Clear',
                        onPressed: () {
                          _searchController.clear();
                          setState(() => _query = '');
                        },
                        icon: const Icon(Icons.close_rounded),
                      )
                    : null,
              ),
              onChanged: (value) => setState(() => _query = value),
            ),
          ),
          SizedBox(
            height: 48,
            child: ListView.separated(
              padding: const EdgeInsets.symmetric(
                horizontal: AppConstants.pagePadding,
              ),
              scrollDirection: Axis.horizontal,
              itemBuilder: (context, index) {
                final cat = categories[index];
                return ChoiceChip(
                  label: Text(cat.label),
                  selected: _selectedCategory == cat.id,
                  onSelected: (_) => setState(() => _selectedCategory = cat.id),
                );
              },
              separatorBuilder: (_, __) => const SizedBox(width: 8),
              itemCount: categories.length,
            ),
          ),
          Expanded(
            child: servicesAsync.when(
              loading: () => Center(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const CircularProgressIndicator(),
                    const SizedBox(height: 12),
                    Text(l10n.loading),
                  ],
                ),
              ),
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
                            ref.invalidate(servicesCatalogProvider(filter)),
                        icon: const Icon(Icons.refresh_rounded),
                        label: Text(l10n.retry),
                      ),
                    ],
                  ),
                ),
              ),
              data: (page) {
                if (page.items.isEmpty) {
                  return Center(child: Text(l10n.servicesEmpty));
                }
                return RefreshIndicator(
                  onRefresh: () async =>
                      ref.invalidate(servicesCatalogProvider(filter)),
                  child: ListView.separated(
                    padding: const EdgeInsets.fromLTRB(
                      AppConstants.pagePadding,
                      AppConstants.spaceSm,
                      AppConstants.pagePadding,
                      100,
                    ),
                    itemCount:
                        page.items.length + (page.fallbackApplied ? 1 : 0),
                    separatorBuilder: (_, __) =>
                        const SizedBox(height: AppConstants.spaceSm),
                    itemBuilder: (context, index) {
                      if (page.fallbackApplied && index == 0) {
                        return GovSaviStatusBadge.warning(
                          label: l10n.servicesFallbackNotice,
                        );
                      }
                      final itemIndex =
                          page.fallbackApplied ? index - 1 : index;
                      final item = page.items[itemIndex];
                      return _ServiceSummaryCard(
                        item: item,
                        onTap: () =>
                            context.push('/services/${item.serviceId}'),
                      );
                    },
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}

class _ServiceSummaryCard extends StatelessWidget {
  const _ServiceSummaryCard({
    required this.item,
    required this.onTap,
  });

  final ServiceSummary item;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);

    return GovSaviCard(
      onTap: onTap,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  item.departmentName,
                  style: theme.textTheme.bodySmall,
                ),
              ),
              GovSaviStatusBadge.verified(
                label:
                    item.isFree ? l10n.servicesFree : l10n.servicesFeeApplied,
              ),
            ],
          ),
          const SizedBox(height: AppConstants.spaceSm),
          Text(item.title, style: theme.textTheme.titleMedium),
          const SizedBox(height: AppConstants.spaceXs),
          Text(
            item.description,
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
            style: theme.textTheme.bodySmall,
          ),
          const SizedBox(height: AppConstants.spaceSm),
          Row(
            children: [
              const Icon(Icons.schedule_rounded, size: 16),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  item.processingTime,
                  style: theme.textTheme.bodySmall,
                ),
              ),
              const Icon(Icons.arrow_forward_rounded, size: 18),
            ],
          ),
        ],
      ),
    );
  }
}
