import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/app/theme/govsavi_theme.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/features/journey_planner/journey_models.dart';
import 'package:govsavi_mobile/features/journey_planner/journey_planner_screen.dart';
import 'package:govsavi_mobile/features/journey_planner/journey_repository.dart';
import 'package:govsavi_mobile/features/services/catalog_models.dart';
import 'package:govsavi_mobile/features/services/catalog_repository.dart';
import 'package:govsavi_mobile/features/services/service_detail_screen.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

class _FailOnceJourneyRepository implements JourneyPlannerRepository {
  int _calls = 0;
  static const _delegate = MockJourneyPlannerRepository(
    simulatedDelay: Duration.zero,
  );

  @override
  Future<JourneyPreview> getPreview({
    required String serviceId,
    required String language,
  }) async {
    if (_calls++ == 0) {
      throw const AppException(
        code: ApiErrorCode.serviceUnavailable,
        message: 'Journey preview unavailable',
        statusCode: 503,
      );
    }
    return _delegate.getPreview(serviceId: serviceId, language: language);
  }
}

class _PendingJourneyRepository implements JourneyPlannerRepository {
  _PendingJourneyRepository(this.result);

  final Completer<JourneyPreview> result;

  @override
  Future<JourneyPreview> getPreview({
    required String serviceId,
    required String language,
  }) =>
      result.future;
}

class _ErrorJourneyRepository implements JourneyPlannerRepository {
  const _ErrorJourneyRepository(this.error);

  final AppException error;

  @override
  Future<JourneyPreview> getPreview({
    required String serviceId,
    required String language,
  }) async =>
      throw error;
}

class _EmptyJourneyRepository implements JourneyPlannerRepository {
  static const _delegate = MockJourneyPlannerRepository(
    simulatedDelay: Duration.zero,
  );

  @override
  Future<JourneyPreview> getPreview({
    required String serviceId,
    required String language,
  }) async {
    final preview = await _delegate.getPreview(
      serviceId: serviceId,
      language: language,
    );
    return JourneyPreview(
      previewReference: preview.previewReference,
      service: preview.service,
      steps: const [],
      requiredDocuments: const [],
      selectedLanguage: preview.selectedLanguage,
      fallbackApplied: preview.fallbackApplied,
      isSyntheticDemo: preview.isSyntheticDemo,
      isPersistent: preview.isPersistent,
      missingInformation: const [
        JourneyMissingInformation.applicationSteps,
        JourneyMissingInformation.requiredDocuments,
      ],
    );
  }
}

Widget _buildHarness({
  required String initialLocation,
  required JourneyPlannerRepository repository,
}) {
  final router = GoRouter(
    initialLocation: initialLocation,
    routes: [
      GoRoute(
        path: '/services/:serviceId',
        builder: (context, state) => ServiceDetailScreen(
          serviceId: state.pathParameters['serviceId'] ?? '',
        ),
      ),
      GoRoute(
        path: '/journey-planner',
        builder: (context, state) => const JourneyPlannerScreen(serviceId: ''),
      ),
      GoRoute(
        path: '/journey-planner/:serviceId',
        builder: (context, state) => JourneyPlannerScreen(
          serviceId: state.pathParameters['serviceId'] ?? '',
        ),
      ),
    ],
  );

  return ProviderScope(
    overrides: [
      journeyPlannerRepositoryProvider.overrideWithValue(repository),
      serviceDetailProvider.overrideWith(
        (ref, serviceId) async => _serviceDetail(serviceId),
      ),
    ],
    child: MaterialApp.router(
      theme: GovSaviTheme.light(),
      routerConfig: router,
      supportedLocales: AppLocalizations.supportedLocales,
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
    ),
  );
}

ServiceDetail _serviceDetail(String serviceId) => ServiceDetail(
      serviceId: serviceId,
      departmentId: 'dept_immigration',
      department: const Department(
        departmentId: 'dept_immigration',
        code: 'DIE',
        name: 'Department of Immigration and Emigration',
        description: '',
        sourceName: 'Demo catalogue',
        verificationStatus: 'verified_official',
        lastReviewedDate: '2026-12-08',
        selectedLanguage: 'en',
        fallbackApplied: false,
      ),
      category: 'identity_and_travel',
      title: 'Passport service',
      description: 'Catalogue description',
      feeStructure: const FeeStructure(
        isFree: false,
        verificationStatus: 'unverified',
      ),
      processingTime: 'Not verified',
      isDemo: true,
      sourceMetadata: const SourceMetadata(
        sourceName: 'Demo catalogue',
        lastReviewedDate: '2026-12-08',
        verificationStatus: 'verified_official',
        disclaimer: 'Prototype data.',
      ),
      selectedLanguage: 'en',
      fallbackApplied: false,
    );

void main() {
  testWidgets(
    'service details open the catalogue-backed journey preview',
    (tester) async {
      await tester.pumpWidget(
        _buildHarness(
          initialLocation: '/services/srv_passport_ordinary',
          repository: const MockJourneyPlannerRepository(
            simulatedDelay: Duration.zero,
          ),
        ),
      );
      await tester.pumpAndSettle();

      final planButton = find.text('Plan this service');
      await tester.ensureVisible(planButton);
      await tester.tap(planButton);
      await tester.pumpAndSettle();

      expect(find.text('Journey Planner'), findsOneWidget);
      expect(
        find.text('Application for an All-Countries Sri Lankan Passport'),
        findsOneWidget,
      );
      expect(find.text('Service ID: srv_passport_ordinary'), findsOneWidget);
      expect(
        find.textContaining('does not confirm eligibility'),
        findsOneWidget,
      );
      final semantics = tester.ensureSemantics();
      expect(
        find.bySemanticsLabel(
          'Step 1. Prepare the application. Complete the current passport application form and obtain the photo studio acknowledgement.',
        ),
        findsOneWidget,
      );
      semantics.dispose();
      await tester.scrollUntilVisible(
        find.text('Gather supporting documents'),
        300,
        scrollable: find.byType(Scrollable).last,
      );
      expect(find.text('Gather supporting documents'), findsOneWidget);

      await tester.scrollUntilVisible(
        find.text('Required documents'),
        300,
        scrollable: find.byType(Scrollable).last,
      );
      expect(find.text('Required documents'), findsOneWidget);
      expect(find.text('National Identity Card (Original and clear copy)'),
          findsOneWidget);
      await tester.scrollUntilVisible(
        find.text('Source and verification'),
        300,
        scrollable: find.byType(Scrollable).last,
      );
      expect(find.text('Source and verification'), findsOneWidget);

      await tester.tap(find.byTooltip('Back'));
      await tester.pumpAndSettle();
      await tester.scrollUntilVisible(
        find.text('Passport service'),
        300,
        scrollable: find.byType(Scrollable).last,
      );
      expect(find.text('Passport service'), findsOneWidget);
    },
  );

  testWidgets('journey preview shows an error and recovers on retry', (
    tester,
  ) async {
    await tester.pumpWidget(
      _buildHarness(
        initialLocation: '/journey-planner/srv_nic_application',
        repository: _FailOnceJourneyRepository(),
      ),
    );
    await tester.pumpAndSettle();

    expect(
      find.text(
        'The service catalogue is temporarily unavailable. Please try again.',
      ),
      findsOneWidget,
    );
    await tester.tap(find.text('Retry'));
    await tester.pumpAndSettle();

    expect(
        find.text('National Identity Card (NIC) Application'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.textContaining('does not provide a document list'),
      300,
      scrollable: find.byType(Scrollable).last,
    );
    expect(
      find.textContaining('does not provide a document list'),
      findsOneWidget,
    );
  });

  for (final (status, code, expected) in [
    (
      404,
      ApiErrorCode.resourceNotFound,
      'A preview is not available for this service.'
    ),
    (
      422,
      ApiErrorCode.invalidRequest,
      'This service preview request is invalid. Check the selected service and try again.'
    ),
    (
      503,
      ApiErrorCode.serviceUnavailable,
      'The service catalogue is temporarily unavailable. Please try again.'
    ),
  ]) {
    testWidgets('localizes HTTP $status as a safe journey message', (
      tester,
    ) async {
      await tester.pumpWidget(
        _buildHarness(
          initialLocation: '/journey-planner/srv_passport_ordinary',
          repository: _ErrorJourneyRepository(AppException(
            code: code,
            message: 'Internal details must not be shown',
            statusCode: status,
          )),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text(expected), findsOneWidget);
      expect(find.text('Internal details must not be shown'), findsNothing);
      expect(find.text('Retry'), findsOneWidget);
    });
  }

  testWidgets('missing service ID shows a safe unavailable state', (
    tester,
  ) async {
    await tester.pumpWidget(
      _buildHarness(
        initialLocation: '/journey-planner',
        repository: const MockJourneyPlannerRepository(
          simulatedDelay: Duration.zero,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(
      find.text('A preview is not available for this service.'),
      findsOneWidget,
    );
  });

  testWidgets('shows loading state before a preview is available', (
    tester,
  ) async {
    final result = Completer<JourneyPreview>();
    await tester.pumpWidget(
      _buildHarness(
        initialLocation: '/journey-planner/srv_passport_ordinary',
        repository: _PendingJourneyRepository(result),
      ),
    );
    await tester.pump();

    expect(find.text('Loading...'), findsOneWidget);

    result.complete(
      await const MockJourneyPlannerRepository(
        simulatedDelay: Duration.zero,
      ).getPreview(
        serviceId: 'srv_passport_ordinary',
        language: 'en',
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Journey Planner'), findsOneWidget);
  });

  testWidgets(
      'renders explicit empty-data messages without implying completion',
      (tester) async {
    await tester.pumpWidget(
      _buildHarness(
        initialLocation: '/journey-planner/srv_passport_ordinary',
        repository: _EmptyJourneyRepository(),
      ),
    );
    await tester.pumpAndSettle();

    await tester.scrollUntilVisible(
      find.text('No steps are available in this preview.'),
      300,
      scrollable: find.byType(Scrollable).last,
    );
    expect(
      find.text('No steps are available in this preview.'),
      findsOneWidget,
    );
    await tester.scrollUntilVisible(
      find.textContaining('does not provide a document list'),
      300,
      scrollable: find.byType(Scrollable).last,
    );
    expect(
      find.textContaining('does not provide a document list'),
      findsOneWidget,
    );
    expect(find.byIcon(Icons.check_circle), findsNothing);
  });
}
