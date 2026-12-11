import 'package:material_ui/material_ui.dart';
import 'package:govsavi_mobile/app/theme/govsavi_colors.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';

/// Builds GovSavi Material 3 themes aligned with `design_system.md` ("Bold Header").
abstract final class GovSaviTheme {
  /// Strict 0 letter-spacing preserves connected Sinhala and Tamil ligatures.
  static TextTheme _buildTextTheme(
      {required Color primaryColor, required Color secondaryColor}) {
    return TextTheme(
      displayLarge: TextStyle(
        fontSize: 32,
        fontWeight: FontWeight.w700,
        height: 40 / 32,
        letterSpacing: 0,
        color: primaryColor,
      ),
      headlineSmall: TextStyle(
        fontSize: 22,
        fontWeight: FontWeight.w600,
        height: 28 / 22,
        letterSpacing: 0,
        color: primaryColor,
      ),
      headlineLarge: TextStyle(
        fontSize: 28,
        fontWeight: FontWeight.w700,
        height: 36 / 28,
        letterSpacing: 0,
        color: primaryColor,
      ),
      headlineMedium: TextStyle(
        fontSize: 24,
        fontWeight: FontWeight.w700,
        height: 32 / 24,
        letterSpacing: 0,
        color: primaryColor,
      ),
      titleLarge: TextStyle(
        fontSize: 22,
        fontWeight: FontWeight.w600,
        height: 28 / 22,
        letterSpacing: 0,
        color: primaryColor,
      ),
      titleMedium: TextStyle(
        fontSize: 18,
        fontWeight: FontWeight.w600,
        height: 24 / 18,
        letterSpacing: 0,
        color: primaryColor,
      ),
      bodyLarge: TextStyle(
        fontSize: 18,
        fontWeight: FontWeight.w400,
        height: 26 / 18,
        letterSpacing: 0,
        color: primaryColor,
      ),
      bodyMedium: TextStyle(
        fontSize: 18,
        fontWeight: FontWeight.w400,
        height: 26 / 18,
        letterSpacing: 0,
        color: primaryColor,
      ),
      bodySmall: TextStyle(
        fontSize: 15,
        fontWeight: FontWeight.w400,
        height: 22 / 15,
        letterSpacing: 0,
        color: secondaryColor,
      ),
      labelLarge: TextStyle(
        fontSize: 18,
        fontWeight: FontWeight.w600,
        height: 24 / 18,
        letterSpacing: 0,
        color: primaryColor,
      ),
      labelMedium: TextStyle(
        fontSize: 15,
        fontWeight: FontWeight.w600,
        height: 20 / 15,
        letterSpacing: 0,
        color: primaryColor,
      ),
    );
  }

  static ThemeData light({bool highContrast = false}) {
    final borderColor =
        highContrast ? GovSaviColors.onSurface : GovSaviColors.border;
    final surfaceColor =
        highContrast ? GovSaviColors.surface : GovSaviColors.surface;
    final scaffoldColor =
        highContrast ? GovSaviColors.surface : GovSaviColors.background;

    final colorScheme = const ColorScheme.light(
      primary: GovSaviColors.primary,
      onPrimary: GovSaviColors.onPrimary,
      primaryContainer: GovSaviColors.tintAlt,
      onPrimaryContainer: GovSaviColors.primaryDark,
      secondary: GovSaviColors.goldAccent,
      onSecondary: GovSaviColors.onGoldAccent,
      secondaryContainer: GovSaviColors.goldTint,
      onSecondaryContainer: GovSaviColors.goldText,
      surface: GovSaviColors.surface,
      onSurface: GovSaviColors.onSurface,
      onSurfaceVariant: GovSaviColors.onSurfaceVariant,
      error: GovSaviColors.error,
      onError: GovSaviColors.onError,
      outline: GovSaviColors.borderStrong,
      outlineVariant: GovSaviColors.border,
    ).copyWith(
      outline: borderColor,
      outlineVariant: borderColor,
    );

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.light,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: scaffoldColor,
      textTheme: _buildTextTheme(
        primaryColor: GovSaviColors.onSurface,
        secondaryColor: highContrast
            ? GovSaviColors.onSurface
            : GovSaviColors.onSurfaceVariant,
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: GovSaviColors.primary,
        foregroundColor: GovSaviColors.onPrimary,
        elevation: 0,
        centerTitle: false,
      ),
      cardTheme: CardThemeData(
        color: surfaceColor,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppConstants.radiusLg),
          side: BorderSide(color: borderColor, width: highContrast ? 1.5 : 1),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: GovSaviColors.primary,
          foregroundColor: GovSaviColors.onPrimary,
          minimumSize: const Size(
              AppConstants.minTouchTarget, AppConstants.buttonHeight),
          shape: const StadiumBorder(),
          elevation: 0,
          textStyle: const TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.w600,
            letterSpacing: 0,
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: GovSaviColors.primary,
          minimumSize: const Size(
              AppConstants.minTouchTarget, AppConstants.buttonHeight),
          side: const BorderSide(color: GovSaviColors.primary, width: 1.5),
          shape: const StadiumBorder(),
          textStyle: const TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.w600,
            letterSpacing: 0,
          ),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: GovSaviColors.surface,
        contentPadding:
            const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppConstants.radiusMd),
          borderSide: BorderSide(color: borderColor),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppConstants.radiusMd),
          borderSide: BorderSide(color: borderColor),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppConstants.radiusMd),
          borderSide: const BorderSide(color: GovSaviColors.primary, width: 2),
        ),
      ),
      dividerTheme: DividerThemeData(color: borderColor, thickness: 1),
    );
  }

  static ThemeData dark({bool highContrast = false}) {
    final borderColor =
        highContrast ? GovSaviColors.darkOnSurface : GovSaviColors.darkRaised;

    final colorScheme = const ColorScheme.dark(
      primary: GovSaviColors.darkPrimary,
      onPrimary: GovSaviColors.darkOnPrimary,
      primaryContainer: GovSaviColors.darkRaised,
      onPrimaryContainer: GovSaviColors.darkOnSurface,
      secondary: GovSaviColors.goldAccent,
      onSecondary: GovSaviColors.onGoldAccent,
      surface: GovSaviColors.darkSurface,
      onSurface: GovSaviColors.darkOnSurface,
      onSurfaceVariant: GovSaviColors.darkOnSurfaceVariant,
      error: Color(0xFFFCA5A5),
      onError: Color(0xFF450A0A),
      outline: GovSaviColors.darkOnSurfaceVariant,
      outlineVariant: GovSaviColors.darkRaised,
    ).copyWith(
      outline: borderColor,
      outlineVariant: borderColor,
    );

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: GovSaviColors.darkBackground,
      textTheme: _buildTextTheme(
        primaryColor: GovSaviColors.darkOnSurface,
        secondaryColor: highContrast
            ? GovSaviColors.darkOnSurface
            : GovSaviColors.darkOnSurfaceVariant,
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: GovSaviColors.darkSurface,
        foregroundColor: GovSaviColors.darkOnSurface,
        elevation: 0,
        centerTitle: false,
      ),
      cardTheme: CardThemeData(
        color: GovSaviColors.darkSurface,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(AppConstants.radiusLg),
          side: BorderSide(color: borderColor, width: highContrast ? 1.5 : 1),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: GovSaviColors.darkPrimary,
          foregroundColor: GovSaviColors.darkOnPrimary,
          minimumSize: const Size(
              AppConstants.minTouchTarget, AppConstants.buttonHeight),
          shape: const StadiumBorder(),
          elevation: 0,
          textStyle: const TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.w600,
            letterSpacing: 0,
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: GovSaviColors.darkOnSurface,
          minimumSize: const Size(
              AppConstants.minTouchTarget, AppConstants.buttonHeight),
          side: BorderSide(color: borderColor, width: 1.5),
          shape: const StadiumBorder(),
          textStyle: const TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.w600,
            letterSpacing: 0,
          ),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: GovSaviColors.darkSurface,
        contentPadding:
            const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppConstants.radiusMd),
          borderSide: BorderSide(color: borderColor),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppConstants.radiusMd),
          borderSide: BorderSide(color: borderColor),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(AppConstants.radiusMd),
          borderSide:
              const BorderSide(color: GovSaviColors.darkPrimary, width: 2),
        ),
      ),
      dividerTheme: DividerThemeData(color: borderColor, thickness: 1),
    );
  }
}
