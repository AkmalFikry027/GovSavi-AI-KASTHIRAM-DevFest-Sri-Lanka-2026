import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/features/authentication/firebase_auth_gateway.dart';
import 'package:govsavi_mobile/features/profile/account_models.dart';
import 'package:govsavi_mobile/features/profile/account_repository.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

/// Step 11 Account Security screen: session revocation & deletion request.
class AccountSecurityScreen extends ConsumerStatefulWidget {
  const AccountSecurityScreen({super.key});

  @override
  ConsumerState<AccountSecurityScreen> createState() =>
      _AccountSecurityScreenState();
}

class _AccountSecurityScreenState extends ConsumerState<AccountSecurityScreen> {
  bool _confirmDeletion = false;
  bool _busy = false;
  String? _message;
  DeletionReceiptModel? _receipt;

  Future<void> _revokeSessions() async {
    if (!await _reauthenticate()) {
      return;
    }
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      await ref.read(accountRepositoryProvider).revokeAllSessions();
      await ref.read(authSessionProvider.notifier).signOut();
      if (mounted) context.go('/welcome');
    } on AppException catch (e) {
      if (mounted) {
        setState(() {
          _message = e.isUnauthorized
              ? AppLocalizations.of(context).accountSecurityRevokeRecent
              : AppLocalizations.of(context).offlineOrError;
        });
      }
    } on AuthFailure {
      if (mounted) {
        setState(() {
          _message = AppLocalizations.of(context).authGenericError;
        });
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _requestDeletion() async {
    if (!_confirmDeletion) return;
    if (!await _reauthenticate()) {
      return;
    }
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      final receipt =
          await ref.read(accountRepositoryProvider).requestAccountDeletion();
      setState(() => _receipt = receipt);
    } on AppException catch (e) {
      if (mounted) {
        setState(() {
          _message = e.isUnauthorized
              ? AppLocalizations.of(context).accountSecurityDeleteRecent
              : AppLocalizations.of(context).offlineOrError;
        });
      }
    } on AuthFailure {
      if (mounted) {
        setState(() {
          _message = AppLocalizations.of(context).authGenericError;
        });
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<bool> _reauthenticate() async {
    final l10n = AppLocalizations.of(context);
    final passwordController = TextEditingController();
    final password = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(l10n.authRecentPasswordTitle),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(l10n.authRecentPasswordBody),
            const SizedBox(height: AppConstants.spaceMd),
            TextField(
              controller: passwordController,
              obscureText: true,
              autofocus: true,
              decoration: InputDecoration(labelText: l10n.passwordLabel),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(l10n.clear),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, passwordController.text),
            child: Text(l10n.signIn),
          ),
        ],
      ),
    );
    passwordController.dispose();
    if (password == null) {
      return false;
    }
    if (password.isEmpty) {
      setState(() => _message = l10n.authPleaseEnterPassword);
      return false;
    }
    try {
      await ref
          .read(authRepositoryProvider)
          .reauthenticateWithPassword(password);
      return true;
    } on AuthFailure {
      if (mounted) {
        setState(() => _message = l10n.authInvalidCredentials);
      }
      return false;
    }
  }

  @override
  Widget build(BuildContext context) {
    final session = ref.watch(authSessionProvider);
    final theme = Theme.of(context);
    final l10n = AppLocalizations.of(context);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.profileAccountSecurity)),
      body: ListView(
        padding: const EdgeInsets.all(AppConstants.pagePadding),
        children: [
          if (!session.isAuthenticated)
            GovSaviCard(
              child: Text(
                l10n.accountSecuritySignInRequired,
                style: theme.textTheme.bodyMedium,
              ),
            )
          else ...[
            if (_message != null) ...[
              GovSaviStatusBadge.error(label: _message!),
              const SizedBox(height: AppConstants.spaceMd),
            ],
            GovSaviCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(l10n.accountSecurityRevokeTitle,
                      style: theme.textTheme.titleMedium),
                  const SizedBox(height: 6),
                  Text(
                    l10n.accountSecurityRevokeBody,
                    style: theme.textTheme.bodySmall,
                  ),
                  const SizedBox(height: AppConstants.spaceMd),
                  OutlinedButton(
                    onPressed: _busy ? null : _revokeSessions,
                    child: Text(l10n.accountSecurityRevokeAction),
                  ),
                ],
              ),
            ),
            const SizedBox(height: AppConstants.spaceLg),
            GovSaviCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(l10n.accountSecurityDeleteTitle,
                      style: theme.textTheme.titleMedium),
                  const SizedBox(height: 6),
                  Text(
                    l10n.accountSecurityDeleteBody,
                    style: theme.textTheme.bodySmall,
                  ),
                  CheckboxListTile(
                    contentPadding: EdgeInsets.zero,
                    value: _confirmDeletion,
                    onChanged: (v) =>
                        setState(() => _confirmDeletion = v ?? false),
                    title: Text(l10n.accountSecurityDeleteConfirm),
                  ),
                  GovSaviPrimaryButton(
                    label: l10n.accountSecurityDeleteAction,
                    onPressed:
                        (_confirmDeletion && !_busy) ? _requestDeletion : null,
                  ),
                ],
              ),
            ),
            if (_receipt != null) ...[
              const SizedBox(height: AppConstants.spaceMd),
              GovSaviStatusBadge.verified(
                label: l10n.accountSecurityReceipt(
                  _receipt!.deletionRequestId,
                ),
              ),
            ],
          ],
        ],
      ),
    );
  }
}
