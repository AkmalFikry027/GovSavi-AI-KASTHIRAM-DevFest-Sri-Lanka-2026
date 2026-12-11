import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/features/authentication/firebase_auth_gateway.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

class SignInScreen extends ConsumerStatefulWidget {
  const SignInScreen({super.key});

  @override
  ConsumerState<SignInScreen> createState() => _SignInScreenState();
}

class _SignInScreenState extends ConsumerState<SignInScreen> {
  final _formKey = GlobalKey<FormState>();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  final _confirmPasswordController = TextEditingController();
  bool _isCreatingAccount = false;
  bool _isRecoveringPassword = false;
  bool _isPasswordVisible = false;
  bool _isBusy = false;
  bool _messageIsError = false;
  String? _message;

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    _confirmPasswordController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) {
      return;
    }
    setState(() {
      _isBusy = true;
      _message = null;
    });

    final repository = ref.read(authRepositoryProvider);
    final email = _emailController.text.trim();
    try {
      if (_isRecoveringPassword) {
        await repository.sendPasswordReset(email);
        if (mounted) {
          setState(() {
            _message = AppLocalizations.of(context).authResetSent;
            _messageIsError = false;
          });
        }
      } else {
        final password = _passwordController.text;
        if (_isCreatingAccount) {
          await repository.createAccount(email: email, password: password);
        } else {
          await repository.signIn(email: email, password: password);
        }
        if (mounted) {
          final from = GoRouterState.of(context).uri.queryParameters['from'];
          final setupUri = Uri(
            path: '/account-setup',
            queryParameters: from == null ? null : {'from': from},
          );
          context.go(setupUri.toString());
        }
      }
    } on AuthFailure catch (failure) {
      if (mounted) {
        setState(() {
          _message = _failureMessage(AppLocalizations.of(context), failure);
          _messageIsError = true;
        });
      }
    } finally {
      if (mounted) {
        setState(() => _isBusy = false);
      }
    }
  }

  String _failureMessage(AppLocalizations l10n, AuthFailure failure) {
    return switch (failure.reason) {
      AuthFailureReason.invalidEmail => l10n.authEmailInvalid,
      AuthFailureReason.emailAlreadyInUse => l10n.authEmailAlreadyInUse,
      AuthFailureReason.weakPassword => l10n.authWeakPassword,
      AuthFailureReason.invalidCredentials => l10n.authInvalidCredentials,
      AuthFailureReason.tooManyRequests => l10n.authTooManyRequests,
      AuthFailureReason.network => l10n.authNetworkError,
      AuthFailureReason.recentLoginRequired => l10n.authRecentPasswordBody,
      AuthFailureReason.unknown => l10n.authGenericError,
    };
  }

  String? _validateEmail(String? value, AppLocalizations l10n) {
    final email = value?.trim() ?? '';
    if (email.isEmpty) {
      return l10n.authEmailRequired;
    }
    if (!RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(email)) {
      return l10n.authEmailInvalid;
    }
    return null;
  }

  String? _validatePassword(String? value, AppLocalizations l10n) {
    if (value == null || value.isEmpty) {
      return l10n.authPasswordRequired;
    }
    if (_isCreatingAccount && value.length < 8) {
      return l10n.authPasswordTooShort;
    }
    return null;
  }

  void _setMode({
    bool? creatingAccount,
    bool? recoveringPassword,
  }) {
    setState(() {
      _isCreatingAccount = creatingAccount ?? _isCreatingAccount;
      _isRecoveringPassword = recoveringPassword ?? _isRecoveringPassword;
      _message = null;
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final sessionExpired = ref.watch(authSessionProvider).sessionExpired;
    final title = _isRecoveringPassword
        ? l10n.authForgotPassword
        : _isCreatingAccount
            ? l10n.authCreateAccountTitle
            : l10n.signIn;

    return Scaffold(
      appBar: AppBar(title: Text(title)),
      body: SafeArea(
        child: Form(
          key: _formKey,
          child: ListView(
            padding: const EdgeInsets.all(AppConstants.pagePadding),
            children: [
              Text(
                title,
                style: Theme.of(context).textTheme.headlineSmall,
              ),
              const SizedBox(height: AppConstants.spaceSm),
              Text(
                _isRecoveringPassword
                    ? l10n.authResetDisclosure
                    : l10n.welcomeSubtitle,
                style: Theme.of(context).textTheme.bodyMedium,
              ),
              const SizedBox(height: AppConstants.spaceLg),
              if (sessionExpired) ...[
                GovSaviStatusBadge.warning(label: l10n.authSessionExpired),
                const SizedBox(height: AppConstants.spaceMd),
              ],
              if (_message != null) ...[
                _messageIsError
                    ? GovSaviStatusBadge.error(label: _message!)
                    : GovSaviStatusBadge.verified(label: _message!),
                const SizedBox(height: AppConstants.spaceMd),
              ],
              TextFormField(
                controller: _emailController,
                keyboardType: TextInputType.emailAddress,
                textInputAction: _isRecoveringPassword
                    ? TextInputAction.done
                    : TextInputAction.next,
                autofillHints: const [AutofillHints.email],
                validator: (value) => _validateEmail(value, l10n),
                decoration: InputDecoration(
                  labelText: l10n.emailLabel,
                  prefixIcon: const Icon(Icons.email_outlined),
                ),
              ),
              if (!_isRecoveringPassword) ...[
                const SizedBox(height: AppConstants.spaceMd),
                TextFormField(
                  controller: _passwordController,
                  obscureText: !_isPasswordVisible,
                  textInputAction: _isCreatingAccount
                      ? TextInputAction.next
                      : TextInputAction.done,
                  autofillHints: [
                    _isCreatingAccount
                        ? AutofillHints.newPassword
                        : AutofillHints.password,
                  ],
                  validator: (value) => _validatePassword(value, l10n),
                  decoration: InputDecoration(
                    labelText: l10n.passwordLabel,
                    prefixIcon: const Icon(Icons.lock_outline_rounded),
                    suffixIcon: IconButton(
                      tooltip: l10n.authTogglePasswordVisibility,
                      onPressed: () => setState(
                        () => _isPasswordVisible = !_isPasswordVisible,
                      ),
                      icon: Icon(
                        _isPasswordVisible
                            ? Icons.visibility_off_outlined
                            : Icons.visibility_outlined,
                      ),
                    ),
                  ),
                ),
              ],
              if (_isCreatingAccount && !_isRecoveringPassword) ...[
                const SizedBox(height: AppConstants.spaceMd),
                TextFormField(
                  controller: _confirmPasswordController,
                  obscureText: !_isPasswordVisible,
                  textInputAction: TextInputAction.done,
                  validator: (value) => value != _passwordController.text
                      ? l10n.authPasswordMismatch
                      : null,
                  decoration: InputDecoration(
                    labelText: l10n.authConfirmPassword,
                    prefixIcon: const Icon(Icons.lock_outline_rounded),
                  ),
                ),
              ],
              if (!_isCreatingAccount && !_isRecoveringPassword)
                Align(
                  alignment: AlignmentDirectional.centerEnd,
                  child: TextButton(
                    onPressed: _isBusy
                        ? null
                        : () => _setMode(recoveringPassword: true),
                    child: Text(l10n.authForgotPassword),
                  ),
                ),
              const SizedBox(height: AppConstants.spaceMd),
              GovSaviPrimaryButton(
                label: _isBusy
                    ? (_isCreatingAccount
                        ? l10n.authCreatingAccount
                        : l10n.authSigningIn)
                    : _isRecoveringPassword
                        ? l10n.authResetPassword
                        : _isCreatingAccount
                            ? l10n.authCreateAccount
                            : l10n.signIn,
                icon: _isBusy
                    ? null
                    : _isRecoveringPassword
                        ? Icons.mark_email_read_outlined
                        : Icons.lock_open_rounded,
                onPressed: _isBusy ? null : _submit,
              ),
              if (!_isRecoveringPassword) ...[
                const SizedBox(height: AppConstants.spaceSm),
                TextButton(
                  onPressed: _isBusy
                      ? null
                      : () => _setMode(
                            creatingAccount: !_isCreatingAccount,
                            recoveringPassword: false,
                          ),
                  child: Text(
                    _isCreatingAccount
                        ? l10n.authAlreadyHaveAccount
                        : l10n.authNoAccount,
                  ),
                ),
              ] else ...[
                TextButton(
                  onPressed: _isBusy
                      ? null
                      : () => _setMode(recoveringPassword: false),
                  child: Text(l10n.signIn),
                ),
              ],
              const SizedBox(height: AppConstants.spaceSm),
              OutlinedButton.icon(
                onPressed: _isBusy ? null : () => context.go('/welcome'),
                icon: const Icon(Icons.explore_outlined),
                label: Text(l10n.continueAsGuest),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
