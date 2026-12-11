import 'package:material_ui/material_ui.dart';

/// Approved GovSavi AI color palette from `design/ui-handover/stitch_govsavi_app/design_system.md`.
abstract final class GovSaviColors {
  // Light surfaces & brand greens
  static const Color primary = Color(0xFF075043);
  static const Color onPrimary = Color(0xFFFFFFFF);
  static const Color primaryDark = Color(0xFF053C32);
  static const Color tintLight = Color(0xFFF0F7F4);
  static const Color tint = Color(0xFFDCEEE6);
  static const Color tintAlt = Color(0xFFDFEEE8);

  // Craft gold accents
  static const Color goldAccent = Color(0xFFD4A853);
  static const Color onGoldAccent = Color(0xFF042F28);
  static const Color goldText = Color(0xFF8A6417);
  static const Color goldTint = Color(0xFFF7EDD3);

  // Light neutrals & warm sand
  static const Color background = Color(0xFFFBF6EA);
  static const Color surface = Color(0xFFFFFFFF);
  static const Color onSurface = Color(0xFF0D1F1A);
  static const Color onSurfaceVariant = Color(0xFF465C55);
  static const Color border = Color(0xFFEADFC5);
  static const Color borderStrong = Color(0xFFCDB98C);

  // Semantic statuses (always pair with icon + text label)
  static const Color success = Color(0xFF15803D);
  static const Color onSuccess = Color(0xFFFFFFFF);
  static const Color warning = Color(0xFFB45309);
  static const Color onWarning = Color(0xFFFFFFFF);
  static const Color error = Color(0xFFB91C1C);
  static const Color onError = Color(0xFFFFFFFF);

  // Dark surfaces
  static const Color darkBackground = Color(0xFF021D19);
  static const Color darkSurface = Color(0xFF062A23);
  static const Color darkRaised = Color(0xFF0B362D);
  static const Color darkOnSurface = Color(0xFFECF4F0);
  static const Color darkOnSurfaceVariant = Color(0xFFA3B8B0);
  static const Color darkPrimary = Color(0xFF6CCFB0);
  static const Color darkOnPrimary = Color(0xFF03291F);
}
