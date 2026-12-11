import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/services/catalog_models.dart';
import 'package:govsavi_mobile/features/services/catalog_repository.dart';
import 'package:govsavi_mobile/features/authentication/firebase_auth_gateway.dart';
import 'package:govsavi_mobile/main.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

void main() {
  testWidgets('Welcome screen enters Guest mode into 5-tab Home shell',
      (tester) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          authStateProvider.overrideWith((ref) => Stream.value(null)),
          connectivityStatusProvider.overrideWith((ref) => Stream.value(true)),
          backendHealthProvider.overrideWith(
            (ref) async => const HealthStatus(
              status: 'ok',
              service: 'GovSavi',
              version: '0.1.0',
            ),
          ),
          servicesCatalogProvider.overrideWith(
            (ref, filter) async => const ServiceListPage(
              items: [],
              total: 0,
              limit: 20,
              offset: 0,
              selectedLanguage: 'en',
              fallbackApplied: false,
            ),
          ),
        ],
        child: const GovSaviApp(),
      ),
    );

    await tester.pumpAndSettle();
    expect(find.text('GovSavi'), findsOneWidget);
    expect(find.text('Browse services as guest'), findsOneWidget);

    await tester.tap(find.text('Browse services as guest'));
    await tester.pumpAndSettle();

    expect(find.text('Quick cockpit'), findsOneWidget);
    expect(find.text('Life Navigator'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('Popular services'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('Popular services'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('SL emergency numbers'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('SL emergency numbers'), findsOneWidget);

    await tester.drag(
      find.byType(CustomScrollView).first,
      const Offset(0, 500),
    );
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Life Navigator'));
    await tester.tap(find.text('Life Navigator'));
    await tester.pumpAndSettle();

    expect(find.text('Select a life event'), findsOneWidget);
  });

  testWidgets('tab navigation preserves the Services search state',
      (tester) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          authStateProvider.overrideWith((ref) => Stream.value(null)),
          connectivityStatusProvider.overrideWith((ref) => Stream.value(true)),
          backendHealthProvider.overrideWith(
            (ref) async => const HealthStatus(
              status: 'ok',
              service: 'GovSavi',
              version: '0.1.0',
            ),
          ),
          servicesCatalogProvider.overrideWith(
            (ref, filter) async => const ServiceListPage(
              items: [],
              total: 0,
              limit: 20,
              offset: 0,
              selectedLanguage: 'en',
              fallbackApplied: false,
            ),
          ),
        ],
        child: const GovSaviApp(),
      ),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Browse services as guest'));
    await tester.pumpAndSettle();

    await tester.tap(find.byIcon(Icons.grid_view_rounded));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField).first, 'Passport');
    await tester.pumpAndSettle();

    await tester.tap(find.byIcon(Icons.home_rounded));
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.grid_view_rounded));
    await tester.pumpAndSettle();

    expect(
      tester.widget<TextField>(find.byType(TextField).first).controller!.text,
      'Passport',
    );
  });

  testWidgets('home quick links wrap at larger system text sizes',
      (tester) async {
    tester.view.physicalSize = const Size(360, 900);
    tester.view.devicePixelRatio = 1;
    tester.platformDispatcher.textScaleFactorTestValue = 1.3;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    addTearDown(tester.platformDispatcher.clearAllTestValues);

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          authStateProvider.overrideWith((ref) => Stream.value(null)),
          connectivityStatusProvider.overrideWith((ref) => Stream.value(true)),
          backendHealthProvider.overrideWith(
            (ref) async => const HealthStatus(
              status: 'ok',
              service: 'GovSavi',
              version: '0.1.0',
            ),
          ),
          servicesCatalogProvider.overrideWith(
            (ref, filter) async => const ServiceListPage(
              items: [],
              total: 0,
              limit: 20,
              offset: 0,
              selectedLanguage: 'en',
              fallbackApplied: false,
            ),
          ),
        ],
        child: const GovSaviApp(),
      ),
    );
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull, reason: 'welcome screen layout');
    await tester.ensureVisible(find.text('Browse services as guest'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Browse services as guest'));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(
      find.text('Accessibility & Language'),
      200,
      scrollable: find.byType(Scrollable).first,
    );

    final accessibilityLink = tester.getRect(
      find.text('Accessibility & Language'),
    );
    expect(accessibilityLink.right, lessThanOrEqualTo(360));
    await tester.scrollUntilVisible(
      find.text('Popular services'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    expect(tester.getRect(find.text('View all')).right, lessThanOrEqualTo(360));
    expect(tester.takeException(), isNull);
  });
}
