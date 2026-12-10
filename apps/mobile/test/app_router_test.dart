import 'package:cupertino_ui/cupertino_ui.dart';
import 'package:flutter_localizations/flutter_localizations.dart'
    hide GlobalCupertinoLocalizations, GlobalMaterialLocalizations;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:govsavi_mobile/app/router/app_router.dart';
import 'package:govsavi_mobile/features/authentication/firebase_auth_gateway.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

void main() {
  testWidgets('unauthenticated deep links to protected routes go to sign-in',
      (tester) async {
    final container = ProviderContainer(
      overrides: [
        authStateProvider.overrideWith((ref) => Stream.value(null)),
        connectivityStatusProvider.overrideWith((ref) => Stream.value(true)),
      ],
    );
    addTearDown(container.dispose);
    final router = container.read(appRouterProvider);

    await tester.pumpWidget(
      UncontrolledProviderScope(
        container: container,
        child: MaterialApp.router(
          routerConfig: router,
          supportedLocales: AppLocalizations.supportedLocales,
          localizationsDelegates: const [
            AppLocalizations.delegate,
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
          ],
        ),
      ),
    );
    await tester.pumpAndSettle();

    for (final protectedPath in [
      '/account-security',
      '/identity-assurance',
      '/voice',
    ]) {
      router.go(protectedPath);
      await tester.pumpAndSettle();

      expect(find.text('Sign in'), findsWidgets);
      expect(router.routeInformationProvider.value.uri.path, '/sign-in');
      expect(
        router.routeInformationProvider.value.uri.queryParameters['from'],
        protectedPath,
      );
    }
  });
}
