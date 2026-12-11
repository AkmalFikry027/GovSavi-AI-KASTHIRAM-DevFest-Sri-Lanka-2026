import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/services/catalog_models.dart';
import 'package:govsavi_mobile/features/services/catalog_repository.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

class ServicesScreen extends ConsumerStatefulWidget {
  const ServicesScreen({
    super.key,
    this.initialQuery,
    this.initialDepartmentId,
  });

  final String? initialQuery;
  final String? initialDepartmentId;

  @override
  ConsumerState<ServicesScreen> createState() => _ServicesScreenState();
}

class _ServicesScreenState extends ConsumerState<ServicesScreen> {
  final _searchController = TextEditingController();
  String _query = '';
  String? _selectedCategory;
  String? _selectedDepartmentId;
  String? _selectedDepartmentName;

  @override
  void initState() {
    super.initState();
    _query = widget.initialQuery?.trim() ?? '';
    _selectedDepartmentId = widget.initialDepartmentId;
    _searchController.text = _query;
  }

  @override
  void didUpdateWidget(covariant ServicesScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.initialQuery != widget.initialQuery) {
      _query = widget.initialQuery?.trim() ?? '';
      _searchController.value = TextEditingValue(
        text: _query,
        selection: TextSelection.collapsed(offset: _query.length),
      );
    }
    if (oldWidget.initialDepartmentId != widget.initialDepartmentId) {
      _selectedDepartmentId = widget.initialDepartmentId;
      _selectedDepartmentName = null;
    }
  }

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
      departmentId: _selectedDepartmentId,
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
                        tooltip: l10n.clear,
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
          Align(
            alignment: Alignment.centerLeft,
            child: Padding(
              padding: const EdgeInsets.symmetric(
                horizontal: AppConstants.pagePadding,
                vertical: AppConstants.spaceXs,
              ),
              child: OutlinedButton.icon(
                onPressed: _chooseDepartment,
                icon: const Icon(Icons.account_balance_outlined),
                label: Text(
                  _selectedDepartmentName ?? l10n.servicesFilterDepartment,
                ),
              ),
            ),
          ),
          Expanded(
            child: servicesAsync.when(
              loading: () => GovSaviLoadingState(label: l10n.loading),
              error: (error, _) => GovSaviErrorState(
                message: l10n.offlineOrError,
                retryLabel: l10n.retry,
                onRetry: () => ref.invalidate(servicesCatalogProvider(filter)),
              ),
              data: (page) {
                final banners = [
                  if (page.fallbackApplied)
                    GovSaviStatusBadge.warning(
                      label: l10n.servicesFallbackNotice,
                    ),
                  if (page.isOfflineCopy)
                    GovSaviStatusBadge.warning(
                      label: l10n.servicesOfflineCache,
                    ),
                ];
                if (page.items.isEmpty) {
                  return Column(
                    children: [
                      for (final banner in banners)
                        Padding(
                          padding: const EdgeInsets.fromLTRB(
                            AppConstants.pagePadding,
                            AppConstants.spaceXs,
                            AppConstants.pagePadding,
                            0,
                          ),
                          child: banner,
                        ),
                      Expanded(
                        child: GovSaviEmptyState(title: l10n.servicesEmpty),
                      ),
                    ],
                  );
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
                    itemCount: page.items.length + banners.length,
                    separatorBuilder: (_, __) =>
                        const SizedBox(height: AppConstants.spaceSm),
                    itemBuilder: (context, index) {
                      if (index < banners.length) {
                        return banners[index];
                      }
                      final itemIndex = index - banners.length;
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

  Future<void> _chooseDepartment() async {
    final l10n = AppLocalizations.of(context);
    try {
      final departments = await ref.read(departmentsListProvider.future);
      if (!mounted) return;
      final selected = await showDialog<String>(
        context: context,
        builder: (context) => SimpleDialog(
          title: Text(l10n.servicesFilterDepartment),
          children: [
            SimpleDialogOption(
              onPressed: () => Navigator.pop(context, ''),
              child: Text(l10n.servicesAllDepartments),
            ),
            for (final department in departments)
              SimpleDialogOption(
                onPressed: () =>
                    Navigator.pop(context, department.departmentId),
                child: Text(department.name),
              ),
          ],
        ),
      );
      if (selected == null) return;
      setState(() {
        _selectedDepartmentId = selected.isEmpty ? null : selected;
        _selectedDepartmentName = selected.isEmpty
            ? null
            : departments
                .where((department) => department.departmentId == selected)
                .map((department) => department.name)
                .firstOrNull;
      });
    } on Exception {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(l10n.offlineOrError)),
      );
    }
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
