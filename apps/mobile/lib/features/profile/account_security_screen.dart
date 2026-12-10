import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/features/profile/account_models.dart';
import 'package:govsavi_mobile/features/profile/account_repository.dart';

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
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      await ref.read(accountRepositoryProvider).revokeAllSessions();
      ref.read(authSessionProvider.notifier).signOut();
      if (mounted) context.go('/welcome');
    } on AppException catch (e) {
      setState(() {
        _message = e.isUnauthorized
            ? 'Recent authentication (within 5 minutes) is required to revoke sessions.'
            : e.message;
      });
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _requestDeletion() async {
    if (!_confirmDeletion) return;
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      final receipt =
          await ref.read(accountRepositoryProvider).requestAccountDeletion();
      setState(() => _receipt = receipt);
    } on AppException catch (e) {
      setState(() {
        _message = e.isUnauthorized
            ? 'Recent authentication (within 5 minutes) is required to request account deletion.'
            : e.message;
      });
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final session = ref.watch(authSessionProvider);
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(title: const Text('Account Security & Privacy')),
      body: ListView(
        padding: const EdgeInsets.all(AppConstants.pagePadding),
        children: [
          if (!session.isAuthenticated)
            GovSaviCard(
              child: Text(
                'Sign in with a Firebase account to manage active sessions or request account deletion.',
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
                  Text('Revoke All Sessions',
                      style: theme.textTheme.titleMedium),
                  const SizedBox(height: 6),
                  Text(
                    'Signs out all active devices by revoking Firebase refresh tokens.',
                    style: theme.textTheme.bodySmall,
                  ),
                  const SizedBox(height: AppConstants.spaceMd),
                  OutlinedButton(
                    onPressed: _busy ? null : _revokeSessions,
                    child: const Text('Revoke all sessions'),
                  ),
                ],
              ),
            ),
            const SizedBox(height: AppConstants.spaceLg),
            GovSaviCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Request Account Deletion',
                      style: theme.textTheme.titleMedium),
                  const SizedBox(height: 6),
                  Text(
                    'Submits a deletion request and immediately restricts ordinary account access.',
                    style: theme.textTheme.bodySmall,
                  ),
                  CheckboxListTile(
                    contentPadding: EdgeInsets.zero,
                    value: _confirmDeletion,
                    onChanged: (v) =>
                        setState(() => _confirmDeletion = v ?? false),
                    title: const Text('Confirm account deletion request'),
                  ),
                  GovSaviPrimaryButton(
                    label: 'Submit deletion request',
                    onPressed:
                        (_confirmDeletion && !_busy) ? _requestDeletion : null,
                  ),
                ],
              ),
            ),
            if (_receipt != null) ...[
              const SizedBox(height: AppConstants.spaceMd),
              GovSaviStatusBadge.verified(
                label:
                    'Deletion requested (Receipt: ${_receipt!.deletionRequestId})',
              ),
            ],
          ],
        ],
      ),
    );
  }
}
