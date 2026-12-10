import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/features/profile/account_models.dart';
import 'package:govsavi_mobile/features/profile/account_repository.dart';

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
    } on AppException catch (e) {
      setState(() => _statusMessage = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _runScenario(String scenarioId) async {
    if (!_confirmSimulation) return;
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
            ? 'Recent authentication (within 5 minutes) is required to run a simulation.'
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
      appBar: AppBar(title: const Text('Simulated Identity Assurance')),
      body: ListView(
        padding: const EdgeInsets.all(AppConstants.pagePadding),
        children: [
          GovSaviStatusBadge.warning(
            label:
                'SIMULATION ONLY — Not authoritative government identity verification.',
          ),
          const SizedBox(height: AppConstants.spaceMd),
          if (!session.isAuthenticated)
            GovSaviCard(
              child: Text(
                'Sign in with a Firebase account to inspect or simulate identity assurance. Guest mode cannot access protected account endpoints.',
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
                  Text('Current Assurance State',
                      style: theme.textTheme.titleMedium),
                  const SizedBox(height: 8),
                  if (_assurance == null)
                    Text('Tap Refresh to load server assurance status.',
                        style: theme.textTheme.bodySmall)
                  else ...[
                    Text('State: ${_assurance!.state}'),
                    Text('Level: ${_assurance!.assuranceLevel}'),
                    Text('Effective: ${_assurance!.currentlyEffective}'),
                    if (_assurance!.simulationNotice != null)
                      Text(_assurance!.simulationNotice!,
                          style: theme.textTheme.bodySmall),
                  ],
                  const SizedBox(height: AppConstants.spaceSm),
                  OutlinedButton(
                    onPressed: _busy ? null : _loadAssurance,
                    child: const Text('Refresh status'),
                  ),
                ],
              ),
            ),
            const SizedBox(height: AppConstants.spaceMd),
            CheckboxListTile(
              value: _confirmSimulation,
              onChanged: (v) => setState(() => _confirmSimulation = v ?? false),
              title: const Text(
                'I understand this is a synthetic demonstration only and not real identity verification.',
              ),
            ),
            const SizedBox(height: AppConstants.spaceSm),
            GovSaviPrimaryButton(
              label: 'Run Demo Success (demo_success_v1)',
              onPressed: (_confirmSimulation && !_busy)
                  ? () => _runScenario('demo_success_v1')
                  : null,
            ),
            const SizedBox(height: AppConstants.spaceSm),
            OutlinedButton(
              onPressed: (_confirmSimulation && !_busy)
                  ? () => _runScenario('demo_rejection_v1')
                  : null,
              child: const Text('Run Demo Rejection (demo_rejection_v1)'),
            ),
            if (_lastResult != null) ...[
              const SizedBox(height: AppConstants.spaceMd),
              GovSaviCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Last Simulation Outcome: ${_lastResult!.outcome}',
                        style: theme.textTheme.titleMedium),
                    Text('Operation ID: ${_lastResult!.operationId}',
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
