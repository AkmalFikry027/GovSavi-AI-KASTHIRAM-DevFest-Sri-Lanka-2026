import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/features/authentication/firebase_auth_gateway.dart';
import 'package:govsavi_mobile/features/profile/account_models.dart';
import 'package:govsavi_mobile/features/profile/account_repository.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

class ProfileScreen extends ConsumerWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final session = ref.watch(authSessionProvider);
    final accountAsync =
        session.isAuthenticated ? ref.watch(citizenAccountProvider) : null;
    final profile = accountAsync?.asData?.value.profile;
    final displayName =
        profile?.preferredDisplayName ?? session.displayName ?? l10n.guestBadge;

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
                        displayName,
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      const SizedBox(height: 4),
                      GovSaviStatusBadge.warning(
                        label: session.isAuthenticated
                            ? l10n.profileSignedIn
                            : l10n.guestBadge,
                      ),
                      if (session.isAuthenticated &&
                          accountAsync?.hasError == true) ...[
                        const SizedBox(height: AppConstants.spaceXs),
                        Text(
                          l10n.offlineOrError,
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                        TextButton(
                          onPressed: () =>
                              ref.invalidate(citizenAccountProvider),
                          child: Text(l10n.retry),
                        ),
                      ],
                    ],
                  ),
                ),
              ],
            ),
          ),
          if (session.isAuthenticated) ...[
            const SizedBox(height: AppConstants.spaceSm),
            OutlinedButton.icon(
              onPressed: profile == null
                  ? null
                  : () => _editProfile(context, ref, profile),
              icon: const Icon(Icons.edit_outlined),
              label: Text(l10n.profileEdit),
            ),
          ],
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
            onPressed: session.isAuthenticated
                ? () async {
                    try {
                      await ref.read(authSessionProvider.notifier).signOut();
                      if (context.mounted) {
                        ref.invalidate(citizenAccountProvider);
                        context.go('/welcome');
                      }
                    } on AuthFailure {
                      if (context.mounted) {
                        ScaffoldMessenger.of(context).showSnackBar(
                          SnackBar(content: Text(l10n.authGenericError)),
                        );
                      }
                    }
                  }
                : () => context.push('/sign-in'),
            icon: const Icon(Icons.logout_rounded),
            label: Text(
              session.isAuthenticated ? l10n.profileSignOut : l10n.signIn,
            ),
          ),
        ],
      ),
    );
  }

  Future<void> _editProfile(
    BuildContext context,
    WidgetRef ref,
    CitizenProfileModel profile,
  ) async {
    final saved = await showDialog<bool>(
      context: context,
      builder: (context) => _ProfileEditDialog(profile: profile),
    );
    if (saved == true && context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(AppLocalizations.of(context).profileSaved)),
      );
    }
  }
}

class _ProfileEditDialog extends ConsumerStatefulWidget {
  const _ProfileEditDialog({required this.profile});

  final CitizenProfileModel profile;

  @override
  ConsumerState<_ProfileEditDialog> createState() => _ProfileEditDialogState();
}

class _ProfileEditDialogState extends ConsumerState<_ProfileEditDialog> {
  late final TextEditingController _displayNameController =
      TextEditingController(text: widget.profile.preferredDisplayName ?? '');
  late GovSaviLanguage _language =
      GovSaviLanguage.fromCode(widget.profile.preferredLanguage);
  bool _saving = false;
  String? _error;

  @override
  void dispose() {
    _displayNameController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return AlertDialog(
      title: Text(l10n.profileEdit),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: _displayNameController,
              maxLength: 100,
              textCapitalization: TextCapitalization.words,
              decoration: InputDecoration(labelText: l10n.profileDisplayName),
            ),
            DropdownButtonFormField<GovSaviLanguage>(
              initialValue: _language,
              decoration: InputDecoration(labelText: l10n.languageLabel),
              items: [
                for (final language in GovSaviLanguage.values)
                  DropdownMenuItem(
                    value: language,
                    child: Text(language.nativeLabel),
                  ),
              ],
              onChanged: _saving
                  ? null
                  : (language) {
                      if (language != null) {
                        setState(() => _language = language);
                      }
                    },
            ),
            if (_error != null) ...[
              const SizedBox(height: AppConstants.spaceSm),
              Text(
                _error!,
                style: TextStyle(color: Theme.of(context).colorScheme.error),
              ),
            ],
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: _saving ? null : () => Navigator.pop(context, false),
          child: Text(l10n.cancel),
        ),
        FilledButton(
          onPressed: _saving ? null : _save,
          child: _saving
              ? const SizedBox.square(
                  dimension: 18,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : Text(l10n.profileSave),
        ),
      ],
    );
  }

  Future<void> _save() async {
    final l10n = AppLocalizations.of(context);
    final displayName = _displayNameController.text.trim();
    if (displayName.isEmpty) {
      setState(() => _error = l10n.profileNameRequired);
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await ref.read(accountRepositoryProvider).updateProfile(
            expectedVersion: widget.profile.version,
            preferredDisplayName: displayName,
            preferredLanguage: _language.code,
            accessibilityPreferences: widget.profile.accessibilityPreferences,
          );
      await ref
          .read(accessibilitySettingsProvider.notifier)
          .setLanguage(_language);
      ref.invalidate(citizenAccountProvider);
      if (mounted) Navigator.pop(context, true);
    } on Exception {
      if (mounted) {
        setState(() {
          _saving = false;
          _error = l10n.applicationError;
        });
      }
    }
  }
}
