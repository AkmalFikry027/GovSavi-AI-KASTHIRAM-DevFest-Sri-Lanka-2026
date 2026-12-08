/// Shared application constants for GovSavi Mobile.
abstract final class AppConstants {
  static const String appName = 'GovSavi';

  /// Default spacing and sizing tokens (8px grid, elder-friendly touch targets).
  static const double spaceXs = 4;
  static const double spaceSm = 8;
  static const double spaceMd = 16;
  static const double pagePadding = 20;
  static const double spaceLg = 24;
  static const double spaceXl = 32;
  static const double minTouchTarget = 48;
  static const double buttonHeight = 56;

  /// Border radius scale matching design_system.md.
  static const double radiusSm = 8;
  static const double radiusMd = 12;
  static const double radiusLg = 16;
  static const double radiusXl = 24;
  static const double radiusNav = 26;

  /// Supported Sri Lankan emergency numbers shown on the home and emergency views.
  static const String emergencyPolice = '119';
  static const String emergencyAmbulance = '1990';
  static const String emergencyGovInfo = '1919';

  /// Safe HTTP timeout for mobile connectivity over rural / slower networks.
  static const Duration apiTimeout = Duration(seconds: 15);
}
