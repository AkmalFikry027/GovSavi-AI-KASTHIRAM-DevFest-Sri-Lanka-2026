import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/app/router/govsavi_nav_shell.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings_screen.dart';
import 'package:govsavi_mobile/features/applications/application_workflow_screen.dart';
import 'package:govsavi_mobile/features/applications/citizen_application_screens.dart';
import 'package:govsavi_mobile/features/assistant/assistant_screen.dart';
import 'package:govsavi_mobile/features/authentication/account_setup_screen.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/features/authentication/sign_in_screen.dart';
import 'package:govsavi_mobile/features/home/home_screen.dart';
import 'package:govsavi_mobile/features/journey_planner/journey_planner_screen.dart';
import 'package:govsavi_mobile/features/life_navigator/life_navigator_screen.dart';
import 'package:govsavi_mobile/features/onboarding/welcome_screen.dart';
import 'package:govsavi_mobile/features/profile/account_security_screen.dart';
import 'package:govsavi_mobile/features/profile/profile_screen.dart';
import 'package:govsavi_mobile/features/services/departments_screen.dart';
import 'package:govsavi_mobile/features/services/service_detail_screen.dart';
import 'package:govsavi_mobile/features/services/services_screen.dart';
import 'package:govsavi_mobile/features/verification/simulated_identity_screen.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';
import 'package:govsavi_mobile/features/voice/voice_assistant_screen.dart';

final _rootNavigatorKey = GlobalKey<NavigatorState>(debugLabel: 'root');

final appRouterProvider = Provider<GoRouter>((ref) {
  final refreshListenable = _RouterRefreshListenable(ref);

  final router = GoRouter(
    navigatorKey: _rootNavigatorKey,
    initialLocation: '/startup',
    refreshListenable: refreshListenable,
    redirect: (context, state) {
      final authSession = ref.read(authSessionProvider);
      final loc = state.matchedLocation;
      final isAuthRoute = loc == '/welcome' || loc == '/sign-in';
      if (!authSession.isReady &&
          loc != '/startup' &&
          loc != '/accessibility') {
        return '/startup';
      }
      if (loc == '/startup' && authSession.isReady) {
        return authSession.isAuthenticated ? '/account-setup' : '/welcome';
      }
      if (loc == '/startup') {
        return null;
      }
      if (authSession.isAuthenticated && loc == '/sign-in') {
        final from = state.uri.queryParameters['from'];
        return from == null
            ? '/account-setup'
            : Uri(
                path: '/account-setup',
                queryParameters: {'from': from},
              ).toString();
      }
      if (_isProtectedLocation(loc) && !authSession.isAuthenticated) {
        return Uri(
          path: '/sign-in',
          queryParameters: {'from': state.uri.toString()},
        ).toString();
      }
      if (!authSession.hasEnteredApp &&
          !isAuthRoute &&
          loc != '/accessibility') {
        return '/welcome';
      }
      if (authSession.hasEnteredApp && loc == '/welcome') {
        return '/home';
      }
      return null;
    },
    routes: [
      GoRoute(
        path: '/startup',
        builder: (context, state) => const _StartupScreen(),
      ),
      GoRoute(
        path: '/welcome',
        builder: (context, state) => const WelcomeScreen(),
      ),
      GoRoute(
        path: '/sign-in',
        builder: (context, state) => const SignInScreen(),
      ),
      GoRoute(
        path: '/account-setup',
        builder: (context, state) => AccountSetupScreen(
          destination: state.uri.queryParameters['from'],
        ),
      ),
      GoRoute(
        path: '/accessibility',
        builder: (context, state) => const AccessibilitySettingsScreen(),
      ),
      GoRoute(
        path: '/departments',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => const DepartmentsScreen(),
      ),
      GoRoute(
        path: '/life-navigator',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => const LifeNavigatorScreen(),
      ),
      GoRoute(
        path: '/journey-planner',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => const JourneyPlannerScreen(serviceId: ''),
      ),
      GoRoute(
        path: '/journey-planner/:serviceId',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => JourneyPlannerScreen(
          serviceId: state.pathParameters['serviceId'] ?? '',
        ),
      ),
      GoRoute(
        path: '/identity-assurance',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => const SimulatedIdentityScreen(),
      ),
      GoRoute(
        path: '/account-security',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => const AccountSecurityScreen(),
      ),
      GoRoute(
        path: '/voice',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => const VoiceAssistantScreen(),
      ),
      GoRoute(
        path: '/applications/new/:serviceId',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => ApplicationWorkflowScreen(
          serviceId: state.pathParameters['serviceId'] ?? '',
        ),
      ),
      GoRoute(
        path: '/applications/draft/:draftId',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => ApplicationWorkflowScreen(
          serviceId: '',
          draftId: state.pathParameters['draftId'],
        ),
      ),
      GoRoute(
        path: '/applications/receipt/:draftId',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => ReceiptScreen(
          draftId: state.pathParameters['draftId'] ?? '',
        ),
      ),
      GoRoute(
        path: '/journeys/saved/:journeyId',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => SavedJourneyScreen(
          journeyId: state.pathParameters['journeyId'] ?? '',
        ),
      ),
      GoRoute(
        path: '/wallet',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => const WalletScreen(),
      ),
      GoRoute(
        path: '/notifications',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) => const NotificationsScreen(),
      ),
      GoRoute(
        path: '/services/:serviceId',
        parentNavigatorKey: _rootNavigatorKey,
        builder: (context, state) {
          final serviceId = state.pathParameters['serviceId'] ?? '';
          return ServiceDetailScreen(serviceId: serviceId);
        },
      ),
      StatefulShellRoute.indexedStack(
        builder: (context, state, navigationShell) {
          return GovSaviNavShell(navigationShell: navigationShell);
        },
        branches: [
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/home',
                builder: (context, state) => const HomeScreen(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/services',
                builder: (context, state) => ServicesScreen(
                  initialQuery: state.uri.queryParameters['q'],
                  initialDepartmentId:
                      state.uri.queryParameters['departmentId'],
                ),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/assistant',
                builder: (context, state) => const AssistantScreen(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/activity',
                builder: (context, state) => const ActivityScreen(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/profile',
                builder: (context, state) => const ProfileScreen(),
              ),
            ],
          ),
        ],
      ),
    ],
  );
  ref.onDispose(router.dispose);
  ref.onDispose(refreshListenable.dispose);
  return router;
});

bool _isProtectedLocation(String location) =>
    location == '/account-setup' ||
    location == '/activity' ||
    location == '/account-security' ||
    location == '/identity-assurance' ||
    location == '/voice' ||
    location.startsWith('/applications/') ||
    location.startsWith('/journeys/saved/') ||
    location == '/wallet' ||
    location == '/notifications';

class _RouterRefreshListenable extends ChangeNotifier {
  _RouterRefreshListenable(Ref ref) {
    ref.listen(authSessionProvider, (previous, next) => notifyListeners());
  }
}

class _StartupScreen extends StatelessWidget {
  const _StartupScreen();

  @override
  Widget build(BuildContext context) => Scaffold(
        body: GovSaviLoadingState(
          label: AppLocalizations.of(context).loading,
        ),
      );
}
