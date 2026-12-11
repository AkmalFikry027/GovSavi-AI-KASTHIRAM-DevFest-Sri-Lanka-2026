import 'package:cupertino_ui/cupertino_ui.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_localizations/flutter_localizations.dart'
    hide GlobalCupertinoLocalizations, GlobalMaterialLocalizations;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/app/config/firebase_runtime.dart';
import 'package:govsavi_mobile/app/router/app_router.dart';
import 'package:govsavi_mobile/app/theme/govsavi_theme.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/applications/application_repository.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await FirebaseRuntime.initialize();
  runApp(
    const ProviderScope(
      child: GovSaviApp(),
    ),
  );
}

class GovSaviApp extends ConsumerWidget {
  const GovSaviApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    ref.listen(authSessionProvider, (previous, next) {
      if (next.isAuthenticated) ref.read(draftSyncCoordinatorProvider);
    });
    final settings = ref.watch(accessibilitySettingsProvider);
    final router = ref.watch(appRouterProvider);

    return MaterialApp.router(
      title: 'GovSavi',
      debugShowCheckedModeBanner: false,
      theme: GovSaviTheme.light(highContrast: settings.highContrast),
      darkTheme: GovSaviTheme.dark(highContrast: settings.highContrast),
      themeMode: settings.darkMode ? ThemeMode.dark : ThemeMode.light,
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
        final mediaQuery = MediaQuery.of(context);
        final systemScale = mediaQuery.textScaler.scale(1.0);
        return MediaQuery(
          data: settings.largerText
              ? mediaQuery.copyWith(
                  textScaler: TextScaler.linear(systemScale * 1.25),
                )
              : mediaQuery.copyWith(
                  textScaler: mediaQuery.textScaler,
                ),
          child: child ?? const SizedBox.shrink(),
        );
      },
    );
  }
}
