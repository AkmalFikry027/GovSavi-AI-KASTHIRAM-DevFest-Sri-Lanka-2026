import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/app/router/govsavi_nav_shell.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings_screen.dart';
import 'package:govsavi_mobile/features/applications/activity_placeholder_screen.dart';
import 'package:govsavi_mobile/features/assistant/assistant_screen.dart';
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
import 'package:govsavi_mobile/features/voice/voice_assistant_screen.dart';

final _rootNavigatorKey = GlobalKey<NavigatorState>(debugLabel: 'root');

final appRouterProvider = Provider<GoRouter>((ref) {
  final authSession = ref.watch(authSessionProvider);

  return GoRouter(
    navigatorKey: _rootNavigatorKey,
    initialLocation: '/welcome',
    redirect: (context, state) {
      final loc = state.matchedLocation;
      final isAuthRoute = loc == '/welcome' || loc == '/sign-in';
      if (!authSession.hasEnteredApp &&
          !isAuthRoute &&
          loc != '/accessibility') {
        return '/welcome';
      }
      if (authSession.hasEnteredApp && isAuthRoute) {
        return '/home';
      }
      return null;
    },
    routes: [
      GoRoute(
        path: '/welcome',
        builder: (context, state) => const WelcomeScreen(),
      ),
      GoRoute(
        path: '/sign-in',
        builder: (context, state) => const SignInScreen(),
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
                builder: (context, state) => const ServicesScreen(),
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
                builder: (context, state) => const ActivityPlaceholderScreen(),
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
});
