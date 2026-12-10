import 'package:flutter/material.dart';
import 'package:govsavi_mobile/app/theme/govsavi_colors.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';

/// Semantic status chip pairing color + icon + label (`design_system.md`).
class GovSaviStatusBadge extends StatelessWidget {
  const GovSaviStatusBadge({
    super.key,
    required this.label,
    required this.icon,
    required this.backgroundColor,
    required this.foregroundColor,
  });

  factory GovSaviStatusBadge.verified({required String label}) =>
      GovSaviStatusBadge(
        label: label,
        icon: Icons.verified_outlined,
        backgroundColor: GovSaviColors.tint,
        foregroundColor: GovSaviColors.success,
      );

  factory GovSaviStatusBadge.warning({required String label}) =>
      GovSaviStatusBadge(
        label: label,
        icon: Icons.info_outline_rounded,
        backgroundColor: GovSaviColors.goldTint,
        foregroundColor: GovSaviColors.warning,
      );

  factory GovSaviStatusBadge.error({required String label}) =>
      GovSaviStatusBadge(
        label: label,
        icon: Icons.error_outline_rounded,
        backgroundColor: Color(0xFFFEE2E2),
        foregroundColor: GovSaviColors.error,
      );

  final String label;
  final IconData icon;
  final Color backgroundColor;
  final Color foregroundColor;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: backgroundColor,
        borderRadius: BorderRadius.circular(AppConstants.radiusSm),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 16, color: foregroundColor),
          const SizedBox(width: 6),
          Flexible(
            child: Text(
              label,
              style: Theme.of(context).textTheme.labelMedium?.copyWith(
                    color: foregroundColor,
                  ),
            ),
          ),
        ],
      ),
    );
  }
}

/// Primary 56dp pill button respecting `design_system.md` (max 1 primary filled per screen).
class GovSaviPrimaryButton extends StatelessWidget {
  const GovSaviPrimaryButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.icon,
    this.isGold = false,
  });

  final String label;
  final VoidCallback? onPressed;
  final IconData? icon;
  final bool isGold;

  @override
  Widget build(BuildContext context) {
    final style = isGold
        ? ElevatedButton.styleFrom(
            backgroundColor: GovSaviColors.goldAccent,
            foregroundColor: GovSaviColors.onGoldAccent,
          )
        : null;

    if (icon != null) {
      return SizedBox(
        width: double.infinity,
        child: ElevatedButton.icon(
          style: style,
          onPressed: onPressed,
          icon: Icon(icon),
          label: Text(label),
        ),
      );
    }
    return SizedBox(
      width: double.infinity,
      child: ElevatedButton(
        style: style,
        onPressed: onPressed,
        child: Text(label),
      ),
    );
  }
}

/// Calm Level-0/1 card with explicit semantic label support and generous touch target.
class GovSaviCard extends StatelessWidget {
  const GovSaviCard({
    super.key,
    required this.child,
    this.onTap,
    this.padding = const EdgeInsets.all(AppConstants.spaceMd),
    this.backgroundColor,
    this.borderColor,
  });

  final Widget child;
  final VoidCallback? onTap;
  final EdgeInsetsGeometry padding;
  final Color? backgroundColor;
  final Color? borderColor;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final shape = RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(AppConstants.radiusLg),
      side: BorderSide(
        color: borderColor ?? theme.colorScheme.outlineVariant,
      ),
    );

    return Material(
      color: backgroundColor ?? theme.colorScheme.surface,
      shape: shape,
      clipBehavior: Clip.antiAlias,
      child: onTap == null
          ? Padding(padding: padding, child: child)
          : InkWell(
              onTap: onTap,
              child: ConstrainedBox(
                constraints: const BoxConstraints(
                  minHeight: AppConstants.minTouchTarget,
                ),
                child: Padding(padding: padding, child: child),
              ),
            ),
    );
  }
}
