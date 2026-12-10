import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/features/authentication/firebase_auth_gateway.dart';
import 'package:govsavi_mobile/features/profile/account_repository.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

class AccountSetupScreen extends ConsumerStatefulWidget {
  const AccountSetupScreen({super.key, this.destination});

  final String? destination;

  @override
  ConsumerState<AccountSetupScreen> createState() => _AccountSetupScreenState();
}

class _AccountSetupScreenState extends ConsumerState<AccountSetupScreen> {
  bool _busy = false;
  bool _started = false;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _initializeAccount());
  }

  Future<void> _initializeAccount() async {
    if (_busy || !mounted) {
      return;
    }
    setState(() {
      _started = true;
      _busy = true;
      _errorMessage = null;
    });
    final language = ref.read(accessibilitySettingsProvider).language;
    try {
      await ref.read(accountRepositoryProvider).initializeAccount(
            preferredLanguage: language.code,
            accessibilityPreferences: ref
                .read(accessibilitySettingsProvider)
                .toBackendAccessibilityJson(),
          );
      ref.invalidate(citizenAccountProvider);
      if (mounted) {
        final destination = _safeDestination(widget.destination);
        context.go(destination);
      }
    } on AppException {
      if (mounted) {
        setState(() => _errorMessage =
            AppLocalizations.of(context).authAccountSetupFailed);
      }
    } on AuthFailure {
      if (mounted) {
        setState(() => _errorMessage =
            AppLocalizations.of(context).authAccountSetupFailed);
      }
    } finally {
      if (mounted) {
        setState(() => _busy = false);
      }
    }
  }

  String _safeDestination(String? destination) {
    if (destination == null ||
        !destination.startsWith('/') ||
        destination.startsWith('//') ||
        destination == '/welcome' ||
        destination == '/sign-in' ||
        destination == '/account-setup') {
      return '/home';
    }
    return destination;
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final session = ref.watch(authSessionProvider);

    if (!session.isAuthenticated) {
      return Scaffold(
        appBar: AppBar(title: Text(l10n.authAccountSetupTitle)),
        body: GovSaviErrorState(
          message: l10n.authSessionExpired,
          retryLabel: l10n.signIn,
          onRetry: () => context.go('/sign-in'),
        ),
      );
    }

    if (!_started || (_busy && _errorMessage == null)) {
      return Scaffold(
        appBar: AppBar(title: Text(l10n.authAccountSetupTitle)),
        body: GovSaviLoadingState(label: l10n.authAccountSetupBody),
      );
    }

    return Scaffold(
      appBar: AppBar(title: Text(l10n.authAccountSetupTitle)),
      body: Padding(
        padding: const EdgeInsets.all(AppConstants.pagePadding),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            GovSaviStatusBadge.error(
                label: _errorMessage ?? l10n.authGenericError),
            const SizedBox(height: AppConstants.spaceMd),
            GovSaviPrimaryButton(
              label: l10n.retry,
              onPressed: _busy ? null : _initializeAccount,
            ),
          ],
        ),
      ),
    );
  }
}
