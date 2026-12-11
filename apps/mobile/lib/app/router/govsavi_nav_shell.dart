import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/app/theme/govsavi_colors.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

/// Five-tab floating capsule bottom navigation shell matching `govsavi_home/code.html`.
class GovSaviNavShell extends ConsumerWidget {
  const GovSaviNavShell({
    super.key,
    required this.navigationShell,
  });

  final StatefulNavigationShell navigationShell;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final currentIndex = navigationShell.currentIndex;
    final isOffline = ref.watch(connectivityStatusProvider).when(
          data: (connected) => !connected,
          loading: () => false,
          error: (error, stackTrace) => true,
        );

    final tabs = [
      (icon: Icons.home_rounded, label: l10n.navHome),
      (icon: Icons.grid_view_rounded, label: l10n.navServices),
      (icon: Icons.smart_toy_outlined, label: l10n.navGovAi),
      (icon: Icons.receipt_long_outlined, label: l10n.navActivity),
      (icon: Icons.person_outline_rounded, label: l10n.navProfile),
    ];

    return Scaffold(
      body: Column(
        children: [
          if (isOffline)
            Semantics(
              liveRegion: true,
              child: Container(
                width: double.infinity,
                padding: const EdgeInsets.all(AppConstants.spaceSm),
                color: Theme.of(context).colorScheme.errorContainer,
                child: Text(
                  l10n.offlineOrError,
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    color: Theme.of(context).colorScheme.onErrorContainer,
                  ),
                ),
              ),
            ),
          Expanded(child: navigationShell),
        ],
      ),
      bottomNavigationBar: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(12, 0, 12, 12),
          child: Container(
            height: 64,
            decoration: BoxDecoration(
              color: GovSaviColors.primaryDark,
              borderRadius: BorderRadius.circular(AppConstants.radiusNav),
              boxShadow: const [
                BoxShadow(
                  color: Color(0x1F0D1F1A),
                  blurRadius: 24,
                  offset: Offset(0, 8),
                ),
              ],
            ),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceAround,
              children: [
                for (var index = 0; index < tabs.length; index++)
                  _NavTabButton(
                    icon: tabs[index].icon,
                    label: tabs[index].label,
                    selected: index == currentIndex,
                    onTap: () => navigationShell.goBranch(
                      index,
                      initialLocation: index == currentIndex,
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _NavTabButton extends StatelessWidget {
  const _NavTabButton({
    required this.icon,
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      selected: selected,
      label: label,
      child: InkWell(
        borderRadius: BorderRadius.circular(AppConstants.radiusNav),
        onTap: onTap,
        child: Container(
          constraints: const BoxConstraints(
            minWidth: AppConstants.minTouchTarget,
            minHeight: AppConstants.minTouchTarget,
          ),
          padding: EdgeInsets.symmetric(
            horizontal: selected ? 14 : 10,
            vertical: 8,
          ),
          decoration: BoxDecoration(
            color: selected ? GovSaviColors.goldAccent : Colors.transparent,
            borderRadius: BorderRadius.circular(AppConstants.radiusNav),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                icon,
                color: selected
                    ? GovSaviColors.onGoldAccent
                    : GovSaviColors.tintLight,
                size: 22,
              ),
              if (selected) ...[
                const SizedBox(width: 6),
                Text(
                  label,
                  style: const TextStyle(
                    color: GovSaviColors.onGoldAccent,
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    letterSpacing: 0,
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
