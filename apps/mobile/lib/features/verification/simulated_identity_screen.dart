import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/features/profile/account_models.dart';
import 'package:govsavi_mobile/features/profile/account_repository.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

/// Step 11 synthetic identity assurance simulation screen.
/// Strictly synthetic: never collects real NIC, passport, or biometric data.
class SimulatedIdentityScreen extends ConsumerStatefulWidget {
  const SimulatedIdentityScreen({super.key});

  @override
  ConsumerState<SimulatedIdentityScreen> createState() =>
      _SimulatedIdentityScreenState();
}

class _SimulatedIdentityScreenState
    extends ConsumerState<SimulatedIdentityScreen> {
  bool _confirmSimulation = false;
  bool _busy = false;
  String? _statusMessage;
  IdentityAssuranceModel? _assurance;
  SimulatedVerificationModel? _lastResult;

  Future<void> _loadAssurance() async {
    setState(() {
      _busy = true;
      _statusMessage = null;
    });
    try {
      final result =
          await ref.read(accountRepositoryProvider).getIdentityAssurance();
      setState(() => _assurance = result);
    } on AppException {
      if (mounted) {
        setState(
            () => _statusMessage = AppLocalizations.of(context).offlineOrError);
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _runScenario(String scenarioId) async {
    if (!_confirmSimulation) return;
    final l10n = AppLocalizations.of(context);
    setState(() {
      _busy = true;
      _statusMessage = null;
    });
    try {
      final result = await ref
          .read(accountRepositoryProvider)
          .simulateIdentityVerification(scenarioId: scenarioId);
      setState(() => _lastResult = result);
      await _loadAssurance();
    } on AppException catch (e) {
      setState(() {
        _statusMessage = e.isUnauthorized
            ? l10n.identityRecentAuthenticationRequired
            : l10n.offlineOrError;
      });
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final session = ref.watch(authSessionProvider);
    final theme = Theme.of(context);
    final l10n = AppLocalizations.of(context);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.profileSimulatedIdentity)),
      body: ListView(
        padding: const EdgeInsets.all(AppConstants.pagePadding),
        children: [
          GovSaviStatusBadge.warning(
            label: l10n.identitySimulationOnly,
          ),
          const SizedBox(height: AppConstants.spaceMd),
          if (!session.isAuthenticated)
            GovSaviCard(
              child: Text(
                l10n.identitySignInRequired,
                style: theme.textTheme.bodyMedium,
              ),
            )
          else ...[
            if (_statusMessage != null) ...[
              GovSaviStatusBadge.error(label: _statusMessage!),
              const SizedBox(height: AppConstants.spaceMd),
            ],
            GovSaviCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(l10n.identityCurrentState,
                      style: theme.textTheme.titleMedium),
                  const SizedBox(height: 8),
                  if (_assurance == null)
                    Text(l10n.identityRefreshPrompt,
                        style: theme.textTheme.bodySmall)
                  else ...[
                    Text(
                      '${l10n.identityStateLabel}: '
                      '${l10n.identityAssuranceState(_assurance!.state)}',
                    ),
                    Text(
                        '${l10n.identityLevelLabel}: ${_assurance!.assuranceLevel}'),
                    Text(
                      '${l10n.identityEffectiveLabel}: '
                      '${l10n.identityEffectiveState(_assurance!.currentlyEffective)}',
                    ),
                  ],
                  const SizedBox(height: AppConstants.spaceSm),
                  OutlinedButton(
                    onPressed: _busy ? null : _loadAssurance,
                    child: Text(l10n.identityRefreshAction),
                  ),
                ],
              ),
            ),
            const SizedBox(height: AppConstants.spaceMd),
            CheckboxListTile(
              value: _confirmSimulation,
              onChanged: (v) => setState(() => _confirmSimulation = v ?? false),
              title: Text(
                l10n.identityConfirmation,
              ),
            ),
            const SizedBox(height: AppConstants.spaceSm),
            GovSaviPrimaryButton(
              label: l10n.identityDemoSuccess,
              onPressed: (_confirmSimulation && !_busy)
                  ? () => _runScenario('demo_success_v1')
                  : null,
            ),
            const SizedBox(height: AppConstants.spaceSm),
            OutlinedButton(
              onPressed: (_confirmSimulation && !_busy)
                  ? () => _runScenario('demo_rejection_v1')
                  : null,
              child: Text(l10n.identityDemoRejection),
            ),
            if (_lastResult != null) ...[
              const SizedBox(height: AppConstants.spaceMd),
              GovSaviCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${l10n.identityLastOutcome}: '
                      '${l10n.identityOutcome(_lastResult!.outcome)}',
                      style: theme.textTheme.titleMedium,
                    ),
                    Text(
                        '${l10n.identityOperationId}: ${_lastResult!.operationId}',
                        style: theme.textTheme.bodySmall),
                  ],
                ),
              ),
            ],
          ],
        ],
      ),
    );
  }
}
