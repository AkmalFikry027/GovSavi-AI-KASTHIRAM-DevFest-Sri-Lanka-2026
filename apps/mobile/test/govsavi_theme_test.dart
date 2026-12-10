import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/app/theme/govsavi_colors.dart';
import 'package:govsavi_mobile/app/theme/govsavi_theme.dart';

void main() {
  test('high-contrast borders apply to shared surfaces in both themes', () {
    expect(
      GovSaviTheme.light(highContrast: true).colorScheme.outlineVariant,
      GovSaviColors.onSurface,
    );
    expect(
      GovSaviTheme.dark(highContrast: true).colorScheme.outlineVariant,
      GovSaviColors.darkOnSurface,
    );
  });

  test('service-title typography has a defined design-system style', () {
    expect(GovSaviTheme.light().textTheme.headlineSmall?.fontSize, 22);
    expect(GovSaviTheme.dark().textTheme.headlineSmall?.fontSize, 22);
  });
}
