import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/app/theme/govsavi_theme.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/life_navigator/life_navigator_models.dart';
import 'package:govsavi_mobile/features/life_navigator/life_navigator_repository.dart';
import 'package:govsavi_mobile/features/life_navigator/life_navigator_screen.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

class _ControlledLifeNavigatorRepository implements LifeNavigatorRepository {
  _ControlledLifeNavigatorRepository({
    this.failOnce = false,
    this.eventsCompleter,
  });

  bool failOnce;
  int detectCalls = 0;
  final Completer<List<LifeEventModel>>? eventsCompleter;
  static const _delegate =
      MockLifeNavigatorRepository(simulatedDelay: Duration.zero);

  @override
  bool get isLiveBackend => false;

  @override
  Future<List<LifeEventModel>> listEvents({required String lang}) async {
    if (eventsCompleter != null) {
      return eventsCompleter!.future;
    }
    if (failOnce) {
      failOnce = false;
      throw const AppException(
        code: ApiErrorCode.serviceUnavailable,
        message: 'Life Navigator unavailable',
        statusCode: 503,
      );
    }
    return _delegate.listEvents(lang: lang);
  }

  @override
  Future<LifeNavigatorGuidanceResult> getGuidanceForEvent({
    required String eventId,
    required String lang,
    Map<String, String> clarifications = const <String, String>{},
  }) =>
      _delegate.getGuidanceForEvent(
        eventId: eventId,
        lang: lang,
        clarifications: clarifications,
      );

  @override
  Future<LifeNavigatorGuidanceResult> detectLifeEvents({
    required String query,
    required String lang,
  }) {
    detectCalls += 1;
    return _delegate.detectLifeEvents(query: query, lang: lang);
  }
}

Widget _buildHarness({
  required LifeNavigatorRepository repository,
  bool darkMode = false,
  double textScale = 1.0,
}) {
  final router = GoRouter(
    initialLocation: '/home',
    routes: [
      GoRoute(
        path: '/home',
        builder: (context, state) => Scaffold(
          body: Center(
            child: ElevatedButton(
              onPressed: () => context.push('/life-navigator'),
              child: const Text('GoLifeNavigator'),
            ),
          ),
        ),
      ),
      GoRoute(
        path: '/life-navigator',
        builder: (context, state) => const LifeNavigatorScreen(),
      ),
      GoRoute(
        path: '/services/:serviceId',
        builder: (context, state) => Scaffold(
          body: Column(
            children: [
              Text('ServiceDetail:${state.pathParameters['serviceId']}'),
              TextButton(
                onPressed: () => context.push(
                  '/journey-planner/${state.pathParameters['serviceId']}',
                ),
                child: const Text('OpenJourneyPlanner'),
              ),
              TextButton(
                onPressed: () => context.pop(),
                child: const Text('BackFromService'),
              ),
            ],
          ),
        ),
      ),
      GoRoute(
        path: '/journey-planner/:serviceId',
        builder: (context, state) => Scaffold(
          body: Column(
            children: [
              Text('JourneyPlanner:${state.pathParameters['serviceId']}'),
              TextButton(
                onPressed: () => context.pop(),
                child: const Text('BackFromJourney'),
              ),
            ],
          ),
        ),
      ),
    ],
  );

  return ProviderScope(
    overrides: [
      lifeNavigatorRepositoryProvider.overrideWithValue(repository),
    ],
    child: Consumer(
      builder: (context, ref, _) {
        final settings = ref.watch(accessibilitySettingsProvider);
        return MaterialApp.router(
          theme: GovSaviTheme.light(highContrast: settings.highContrast),
          darkTheme: GovSaviTheme.dark(highContrast: settings.highContrast),
          themeMode: darkMode ? ThemeMode.dark : ThemeMode.light,
          locale: settings.language.locale,
          supportedLocales: AppLocalizations.supportedLocales,
          localizationsDelegates: const [
            AppLocalizations.delegate,
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
          ],
          routerConfig: router,
          builder: (context, child) {
            return MediaQuery(
              data: MediaQuery.of(context).copyWith(
                textScaler: TextScaler.linear(textScale),
              ),
              child: child ?? const SizedBox.shrink(),
            );
          },
        );
      },
    ),
  );
}

Future<void> _openLifeNavigatorFromHome(WidgetTester tester) async {
  await tester.pump();
  await tester.tap(find.text('GoLifeNavigator'));
  await tester.pump(const Duration(milliseconds: 350));
  await tester.pump();
}

Future<void> _scrollLifeNavigatorTo(WidgetTester tester, Finder target) async {
  final scrollView = find.byType(CustomScrollView).first;
  for (var attempt = 0; attempt < 12; attempt++) {
    await tester.drag(scrollView, const Offset(0, 500));
    await tester.pumpAndSettle();
  }

  final viewport = tester.getRect(scrollView);
  for (var attempt = 0; attempt < 12; attempt++) {
    if (target.evaluate().isNotEmpty) {
      final targetRect = tester.getRect(target.first);
      if (targetRect.top >= viewport.top &&
          targetRect.bottom <= viewport.bottom) {
        return;
      }
    }
    await tester.drag(scrollView, const Offset(0, -300));
    await tester.pumpAndSettle();
  }
  fail('Could not find target while scrolling: $target');
}

void main() {
  testWidgets(
      'LifeNavigatorScreen selects events, applies clarifications, and navigates',
      (tester) async {
    await tester.pumpWidget(
      _buildHarness(
        repository:
            const MockLifeNavigatorRepository(simulatedDelay: Duration.zero),
      ),
    );
    await _openLifeNavigatorFromHome(tester);

    expect(find.text('Life Navigator'), findsOneWidget);
    expect(
      find.text(
        'Simulated guidance · Backend Life Navigator API not connected',
      ),
      findsOneWidget,
    );
    expect(find.text('Birth of a child'), findsOneWidget);
    expect(find.text('International travel'), findsOneWidget);
    expect(find.text('Retirement'), findsOneWidget);
    await _scrollLifeNavigatorTo(
      tester,
      find.text('Issuance of Certified Copy of Birth Certificate'),
    );
    expect(
      find.text('Issuance of Certified Copy of Birth Certificate'),
      findsOneWidget,
    );

    // Clarification option changes guidance explanation.
    await tester.ensureVisible(find.text('Home / Other'));
    await tester.tap(find.text('Home / Other'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Divisional Secretariat'), findsWidgets);

    // Switch to International travel and verify service detail navigation.
    await _scrollLifeNavigatorTo(tester, find.text('International travel'));
    await tester.tap(find.text('International travel'));
    await tester.pumpAndSettle();

    await _scrollLifeNavigatorTo(
      tester,
      find.text('Ordinary Passport Application'),
    );
    expect(find.text('Ordinary Passport Application'), findsOneWidget);
    await _scrollLifeNavigatorTo(
      tester,
      find.text('National Identity Card (Original and clear copy)'),
    );
    expect(
      find.text('National Identity Card (Original and clear copy)'),
      findsOneWidget,
    );

    final openServiceFinder = find.text('Open service details');
    await _scrollLifeNavigatorTo(
      tester,
      openServiceFinder,
    );
    await tester.tap(openServiceFinder.first);
    await tester.pumpAndSettle();
    expect(find.text('ServiceDetail:srv_passport_ordinary'), findsOneWidget);
    await tester.tap(find.text('OpenJourneyPlanner'));
    await tester.pumpAndSettle();
    expect(find.text('JourneyPlanner:srv_passport_ordinary'), findsOneWidget);
  });

  testWidgets(
      'LifeNavigatorScreen switches across EN, SI, TA and supports back',
      (tester) async {
    tester.view.physicalSize = const Size(1200, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(
      _buildHarness(
        repository:
            const MockLifeNavigatorRepository(simulatedDelay: Duration.zero),
        darkMode: true,
        textScale: 1.25,
      ),
    );
    await _openLifeNavigatorFromHome(tester);

    // Cycle EN -> SI
    await tester.tap(find.text('EN'));
    await tester.pumpAndSettle();
    expect(find.text('ජීවිත මඟපෙන්වන්නා'), findsOneWidget);
    expect(find.text('නව උපතක්'), findsOneWidget);

    // Cycle SI -> TA
    await tester.tap(find.text('සිං'));
    await tester.pumpAndSettle();
    expect(find.text('வாழ்க்கை வழிகாட்டி'), findsOneWidget);
    expect(find.text('குழந்தை பிறப்பு'), findsOneWidget);

    // Back navigation returns to Home
    await tester.tap(find.byIcon(Icons.arrow_back_rounded));
    await tester.pumpAndSettle();
    expect(find.text('GoLifeNavigator'), findsOneWidget);
  });

  testWidgets(
      'birth and retirement recommendations preserve service IDs into Journey Planner',
      (tester) async {
    await tester.pumpWidget(
      _buildHarness(
        repository:
            const MockLifeNavigatorRepository(simulatedDelay: Duration.zero),
      ),
    );
    await _openLifeNavigatorFromHome(tester);

    for (final scenario in const [
      ('Birth of a child', 'srv_birth_certificate_copy'),
      ('Retirement', 'srv_senior_pension'),
    ]) {
      await _scrollLifeNavigatorTo(tester, find.text(scenario.$1));
      await tester.tap(find.text(scenario.$1));
      await tester.pumpAndSettle();
      final openService = find.text('Open service details');
      await _scrollLifeNavigatorTo(
        tester,
        openService,
      );
      await tester.tap(openService.first);
      await tester.pumpAndSettle();
      expect(find.text('ServiceDetail:${scenario.$2}'), findsOneWidget);
      if (scenario.$2 == 'srv_senior_pension') {
        await tester.scrollUntilVisible(
          find.text('Source record not verified'),
          300,
          scrollable: find.byType(Scrollable).last,
        );
        expect(find.text('Source record not verified'), findsOneWidget);
      }

      await tester.tap(find.text('OpenJourneyPlanner'));
      await tester.pumpAndSettle();
      expect(find.text('JourneyPlanner:${scenario.$2}'), findsOneWidget);

      await tester.tap(find.text('BackFromJourney'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('BackFromService'));
      await tester.pumpAndSettle();
    }
  });

  testWidgets(
      'LifeNavigatorScreen displays loading state while fetching events',
      (tester) async {
    final completer = Completer<List<LifeEventModel>>();
    await tester.pumpWidget(
      _buildHarness(
        repository:
            _ControlledLifeNavigatorRepository(eventsCompleter: completer),
      ),
    );
    await _openLifeNavigatorFromHome(tester);
    expect(find.text('Loading...'), findsWidgets);

    completer.complete(
      await const MockLifeNavigatorRepository(simulatedDelay: Duration.zero)
          .listEvents(lang: 'en'),
    );
    await tester.pumpAndSettle();
    await _scrollLifeNavigatorTo(
      tester,
      find.text('Issuance of Certified Copy of Birth Certificate'),
    );
    expect(
      find.text('Issuance of Certified Copy of Birth Certificate'),
      findsOneWidget,
    );
  });

  testWidgets(
      'LifeNavigatorScreen rejects queries shorter than backend minimum',
      (tester) async {
    final repo = _ControlledLifeNavigatorRepository();
    await tester.pumpWidget(_buildHarness(repository: repo));
    await _openLifeNavigatorFromHome(tester);

    await tester.enterText(find.byType(TextField), 'x');
    tester.testTextInput.hide();
    await tester.pumpAndSettle();
    final findServicesFinder = find.text('Find services');
    await _scrollLifeNavigatorTo(
      tester,
      findServicesFinder,
    );
    await tester.tap(findServicesFinder);
    await tester.pumpAndSettle();

    expect(find.text('Please enter at least 2 characters.'), findsOneWidget);
    expect(repo.detectCalls, 0);
  });

  testWidgets(
      'LifeNavigatorScreen recovers on Retry, handles empty search, and blocks PII before repo',
      (tester) async {
    final repo = _ControlledLifeNavigatorRepository(failOnce: true);
    await tester.pumpWidget(_buildHarness(repository: repo));
    await _openLifeNavigatorFromHome(tester);

    final retryFinder = find.text('Retry');
    await _scrollLifeNavigatorTo(
      tester,
      retryFinder,
    );
    await tester.tap(retryFinder);
    await tester.pumpAndSettle();
    await _scrollLifeNavigatorTo(
      tester,
      find.text('Issuance of Certified Copy of Birth Certificate'),
    );
    expect(
      find.text('Issuance of Certified Copy of Birth Certificate'),
      findsOneWidget,
    );

    // Sensitive NIC input must be blocked before calling repository.
    await tester.enterText(find.byType(TextField), 'NIC 1990 1234 5678');
    tester.testTextInput.hide();
    await tester.pumpAndSettle();
    final findServicesFinder = find.text('Find services');
    await _scrollLifeNavigatorTo(
      tester,
      findServicesFinder,
    );
    await tester.tap(findServicesFinder);
    await tester.pumpAndSettle();
    expect(find.text('Privacy protection active'), findsOneWidget);
    expect(repo.detectCalls, 0);

    // Unrecognized query displays empty state and resets cleanly.
    await tester.enterText(find.byType(TextField), 'unrelated astronomy');
    tester.testTextInput.hide();
    await tester.pumpAndSettle();
    await _scrollLifeNavigatorTo(
      tester,
      findServicesFinder,
    );
    await tester.tap(findServicesFinder);
    await tester.pumpAndSettle();
    expect(repo.detectCalls, 1);
    expect(find.text('No matching life event found'), findsOneWidget);
    expect(
      find.text(
        'Simulated informational guide only. Recommendations do not determine official eligibility or submit an application.',
      ),
      findsOneWidget,
    );

    final resetFinder = find.text('Show life events');
    await tester.ensureVisible(resetFinder);
    await tester.tap(resetFinder);
    await tester.pumpAndSettle();
    expect(
      find.text('Issuance of Certified Copy of Birth Certificate'),
      findsOneWidget,
    );
  });
}
