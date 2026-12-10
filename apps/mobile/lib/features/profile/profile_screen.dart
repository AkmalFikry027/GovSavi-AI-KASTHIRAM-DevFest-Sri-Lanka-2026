import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

class ProfileScreen extends ConsumerWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final session = ref.watch(authSessionProvider);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.profileTitle)),
      body: ListView(
        padding: const EdgeInsets.all(AppConstants.pagePadding),
        children: [
          GovSaviCard(
            child: Row(
              children: [
                const CircleAvatar(
                  radius: 26,
                  child: Icon(Icons.person_outline_rounded),
                ),
                const SizedBox(width: AppConstants.spaceMd),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        session.displayName ?? l10n.guestBadge,
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      const SizedBox(height: 4),
                      GovSaviStatusBadge.warning(
                        label: session.isAuthenticated
                            ? l10n.profileSignedIn
                            : l10n.guestBadge,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: AppConstants.spaceMd),
          GovSaviCard(
            onTap: () => context.push('/accessibility'),
            child: Row(
              children: [
                const Icon(Icons.accessibility_new_rounded),
                const SizedBox(width: AppConstants.spaceMd),
                Expanded(
                  child: Text(
                    l10n.accessibilityTitle,
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                ),
                const Icon(Icons.chevron_right_rounded),
              ],
            ),
          ),
          const SizedBox(height: AppConstants.spaceSm),
          GovSaviCard(
            onTap: () => context.push('/identity-assurance'),
            child: Row(
              children: [
                const Icon(Icons.verified_user_outlined),
                const SizedBox(width: AppConstants.spaceMd),
                Expanded(
                  child: Text(
                    l10n.profileSimulatedIdentity,
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                ),
                const Icon(Icons.chevron_right_rounded),
              ],
            ),
          ),
          const SizedBox(height: AppConstants.spaceSm),
          GovSaviCard(
            onTap: () => context.push('/account-security'),
            child: Row(
              children: [
                const Icon(Icons.security_rounded),
                const SizedBox(width: AppConstants.spaceMd),
                Expanded(
                  child: Text(
                    l10n.profileAccountSecurity,
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                ),
                const Icon(Icons.chevron_right_rounded),
              ],
            ),
          ),
          const SizedBox(height: AppConstants.spaceLg),
          OutlinedButton.icon(
            onPressed: () {
              ref.read(authSessionProvider.notifier).signOut();
              context.go('/welcome');
            },
            icon: const Icon(Icons.logout_rounded),
            label: Text(
                session.isAuthenticated ? l10n.profileSignOut : l10n.signIn),
          ),
        ],
      ),
    );
  }
}
