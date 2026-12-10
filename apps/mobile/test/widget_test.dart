import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/services/catalog_models.dart';
import 'package:govsavi_mobile/features/services/catalog_repository.dart';
import 'package:govsavi_mobile/main.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

void main() {
  testWidgets('Welcome screen enters Guest mode into 5-tab Home shell',
      (tester) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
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
}
