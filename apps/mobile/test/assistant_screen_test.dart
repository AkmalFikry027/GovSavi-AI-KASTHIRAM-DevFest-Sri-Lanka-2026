import 'dart:async';

import 'package:cupertino_ui/cupertino_ui.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_localizations/flutter_localizations.dart'
    hide GlobalCupertinoLocalizations, GlobalMaterialLocalizations;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/app/theme/govsavi_theme.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/assistant/assistant_models.dart';
import 'package:govsavi_mobile/features/assistant/assistant_repository.dart';
import 'package:govsavi_mobile/features/assistant/assistant_screen.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

class _ControlledAssistantRepository implements AssistantRepository {
  _ControlledAssistantRepository({
    this.failOnce = false,
    this.completer,
    this.response,
  });

  bool failOnce;
  int calls = 0;
  final Completer<AssistantAnswer>? completer;
  final AssistantAnswer? response;

  @override
  bool get isLiveBackend => false;

  @override
  Future<AssistantAnswer> askQuestion({
    required String question,
    required String preferredLanguage,
    String? serviceId,
  }) async {
    calls += 1;
    if (completer != null) {
      return completer!.future;
    }
    if (response != null) {
      return response!;
    }
    if (failOnce) {
      failOnce = false;
      throw const AppException(
        code: ApiErrorCode.serviceUnavailable,
        message: 'Service temporarily unavailable.',
        statusCode: 503,
      );
    }
    return const MockAssistantRepository(simulatedDelay: Duration.zero)
        .askQuestion(
      question: question,
      preferredLanguage: preferredLanguage,
      serviceId: serviceId,
    );
  }
}

Widget _buildTestHarness({
  required AssistantRepository repository,
}) {
  final router = GoRouter(
    initialLocation: '/assistant',
    routes: [
      GoRoute(
        path: '/assistant',
        builder: (context, state) => const AssistantScreen(),
      ),
      GoRoute(
        path: '/services/:serviceId',
        builder: (context, state) => Scaffold(
          body: Column(
            children: [
              Text('Service:${state.pathParameters['serviceId']}'),
              TextButton(
                onPressed: () => context.push(
                  '/journey-planner/${state.pathParameters['serviceId']}',
                ),
                child: const Text('OpenJourneyPlanner'),
              ),
            ],
          ),
        ),
      ),
      GoRoute(
        path: '/journey-planner/:serviceId',
        builder: (context, state) => Scaffold(
          body: Text('JourneyPlanner:${state.pathParameters['serviceId']}'),
        ),
      ),
    ],
  );

  return ProviderScope(
    overrides: [
      assistantRepositoryProvider.overrideWithValue(repository),
    ],
    child: Consumer(
      builder: (context, ref, _) {
        final settings = ref.watch(accessibilitySettingsProvider);
        return MaterialApp.router(
          theme: GovSaviTheme.light(),
          locale: settings.language.locale,
          supportedLocales: AppLocalizations.supportedLocales,
          localizationsDelegates: const [
            AppLocalizations.delegate,
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
          ],
          routerConfig: router,
        );
      },
    ),
  );
}

void main() {
  testWidgets('clearing chat discards an answer still in flight',
      (tester) async {
    final completer = Completer<AssistantAnswer>();
    await tester.pumpWidget(
      _buildTestHarness(
        repository: _ControlledAssistantRepository(completer: completer),
      ),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('Passport renewal'));
    await tester.pump();
    await tester.tap(find.byTooltip('Clear chat'));
    await tester.pump();
    completer.complete(const AssistantAnswer(
      answer: 'Stale synthetic answer',
      language: 'en',
      status: AssistantAnswerStatus.insufficientInformation,
    ));
    await tester.pumpAndSettle();
    expect(find.text('Stale synthetic answer'), findsNothing);
    expect(find.text('Preparing guidance...'), findsNothing);
  });

  testWidgets('backend privacy refusal removes the submitted user message',
      (tester) async {
    await tester.pumpWidget(
      _buildTestHarness(
        repository: _ControlledAssistantRepository(
          response: const AssistantAnswer(
            answer: 'Please ask without private information.',
            language: 'en',
            status: AssistantAnswerStatus.sensitiveInputRejected,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tester.enterText(
        find.byType(TextField), 'synthetic backend-only refusal');
    await tester.tap(find.byIcon(Icons.send_rounded));
    await tester.pumpAndSettle();
    expect(find.text('synthetic backend-only refusal'), findsNothing);
    expect(
        find.text('Please ask without private information.'), findsOneWidget);
  });

  testWidgets(
      'AssistantScreen renders quick prompts, demo badge, and sends query',
      (tester) async {
    await tester.pumpWidget(
      _buildTestHarness(
        repository:
            const MockAssistantRepository(simulatedDelay: Duration.zero),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Ask GovSavi'), findsOneWidget);
    expect(
      find.text('Simulated local guidance · Backend AI API not connected'),
      findsOneWidget,
    );
    expect(find.text('Birth certificate'), findsOneWidget);
    expect(find.text('Passport renewal'), findsOneWidget);
    expect(find.text('Senior pension'), findsOneWidget);

    await tester.tap(find.text('Birth certificate'));
    await tester.pumpAndSettle();

    expect(find.text('Birth Certificate Copy'), findsOneWidget);
    expect(find.text('Open service guide'), findsOneWidget);
    expect(find.text('Sources'), findsOneWidget);
    expect(
      find.text(
          'Demonstration information · Not an official government decision'),
      findsOneWidget,
    );

    await tester.tap(find.text('Open service guide'));
    await tester.pumpAndSettle();
    expect(find.text('Service:srv_birth_certificate_copy'), findsOneWidget);
    await tester.tap(find.text('OpenJourneyPlanner'));
    await tester.pumpAndSettle();
    expect(
        find.text('JourneyPlanner:srv_birth_certificate_copy'), findsOneWidget);
  });

  testWidgets('AssistantScreen displays loading indicator while waiting',
      (tester) async {
    final completer = Completer<AssistantAnswer>();
    await tester.pumpWidget(
      _buildTestHarness(
        repository: _ControlledAssistantRepository(completer: completer),
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.text('Passport renewal'));
    await tester.pump();

    expect(find.text('Preparing guidance...'), findsOneWidget);

    completer.complete(
      const AssistantAnswer(
        answer: 'Passport guidance ready.',
        language: 'en',
        status: AssistantAnswerStatus.syntheticDemonstration,
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Passport guidance ready.'), findsOneWidget);
  });

  testWidgets('passport answer carries its service ID into Journey Planner',
      (tester) async {
    await tester.pumpWidget(
      _buildTestHarness(
        repository:
            const MockAssistantRepository(simulatedDelay: Duration.zero),
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.text('Passport renewal'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Open service guide'));
    await tester.pumpAndSettle();
    expect(find.text('Service:srv_passport_ordinary'), findsOneWidget);

    await tester.tap(find.text('OpenJourneyPlanner'));
    await tester.pumpAndSettle();
    expect(find.text('JourneyPlanner:srv_passport_ordinary'), findsOneWidget);
  });

  testWidgets('opens a catalogue service when GovAI supplies only its ID',
      (tester) async {
    await tester.pumpWidget(
      _buildTestHarness(
        repository: _ControlledAssistantRepository(
          response: const AssistantAnswer(
            answer: 'Grounded passport guidance.',
            language: 'en',
            status: AssistantAnswerStatus.groundedAnswer,
            isDemonstration: false,
            suggestedServiceId: 'srv_passport_ordinary',
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tester.enterText(
      find.byType(TextField),
      'How do I apply for a passport?',
    );
    await tester.tap(find.byIcon(Icons.send_rounded));
    await tester.pumpAndSettle();

    expect(find.text('Open service guide'), findsOneWidget);
    await tester.tap(find.text('Open service guide'));
    await tester.pumpAndSettle();
    expect(find.text('Service:srv_passport_ordinary'), findsOneWidget);
  });

  testWidgets('does not show service recommendation for insufficient answers',
      (tester) async {
    await tester.pumpWidget(
      _buildTestHarness(
        repository: _ControlledAssistantRepository(
          response: const AssistantAnswer(
            answer: 'Please provide a more specific service question.',
            language: 'en',
            status: AssistantAnswerStatus.insufficientInformation,
            suggestedServiceId: 'srv_passport_ordinary',
            suggestedServiceTitle: 'Ordinary Passport Application',
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'Tell me something');
    await tester.tap(find.byIcon(Icons.send_rounded));
    await tester.pumpAndSettle();

    expect(
      find.text('Please provide a more specific service question.'),
      findsOneWidget,
    );
    expect(find.text('Open service guide'), findsNothing);
  });

  testWidgets(
      'AssistantScreen recovers from error on Retry and blocks NIC input',
      (tester) async {
    final repo = _ControlledAssistantRepository(failOnce: true);
    await tester.pumpWidget(_buildTestHarness(repository: repo));
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField), 'Senior pension');
    await tester.tap(find.byIcon(Icons.send_rounded));
    await tester.pumpAndSettle();

    expect(find.text('Retry'), findsOneWidget);
    expect(
      find.text(
        'GovAI is temporarily unavailable. Check your connection and retry.',
      ),
      findsOneWidget,
    );
    await tester.tap(find.text('Retry'));
    await tester.pumpAndSettle();

    expect(find.text('Senior Pension Services'), findsOneWidget);

    final callsBeforeBlockedInput = repo.calls;
    await tester.enterText(find.byType(TextField), 'Check NIC 199012345678');
    await tester.tap(find.byIcon(Icons.send_rounded));
    await tester.pumpAndSettle();

    expect(find.text('Privacy protection active'), findsOneWidget);
    expect(repo.calls, callsBeforeBlockedInput);
    expect(find.text('Check NIC 199012345678'), findsNothing);
  });
}
