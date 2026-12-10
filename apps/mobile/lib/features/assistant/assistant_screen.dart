import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/app/theme/govsavi_colors.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/assistant/assistant_controller.dart';
import 'package:govsavi_mobile/features/assistant/assistant_models.dart';
import 'package:govsavi_mobile/features/assistant/assistant_repository.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

/// Grounded & simulated GovAI chat screen aligned with
/// `design/ui-handover/stitch_govsavi_app/govsavi_ask_govsavi/code.html`.
class AssistantScreen extends ConsumerStatefulWidget {
  const AssistantScreen({super.key});

  @override
  ConsumerState<AssistantScreen> createState() => _AssistantScreenState();
}

class _AssistantScreenState extends ConsumerState<AssistantScreen> {
  final TextEditingController _inputController = TextEditingController();
  final ScrollController _scrollController = ScrollController();

  @override
  void dispose() {
    _inputController.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  List<AssistantQuickPrompt> _quickPrompts(AppLocalizations l10n) {
    return [
      AssistantQuickPrompt(
        id: 'birth',
        label: l10n.govAiQuickBirth,
        question: l10n.govAiQuickBirth,
        serviceId: 'srv_birth_certificate_copy',
      ),
      AssistantQuickPrompt(
        id: 'passport',
        label: l10n.govAiQuickPassport,
        question: l10n.govAiQuickPassport,
        serviceId: 'srv_passport_ordinary',
      ),
      AssistantQuickPrompt(
        id: 'pension',
        label: l10n.govAiQuickPension,
        question: l10n.govAiQuickPension,
        serviceId: 'srv_senior_pension',
      ),
      AssistantQuickPrompt(
        id: 'tin',
        label: l10n.govAiQuickTin,
        question: l10n.govAiQuickTin,
        serviceId: 'srv_tin_registration',
      ),
    ];
  }

  Future<void> _submitCurrentInput() async {
    final text = _inputController.text.trim();
    if (text.isEmpty) {
      return;
    }
    _inputController.clear();
    await ref.read(assistantChatProvider.notifier).sendQuestion(text);
    _scrollToBottom();
  }

  Future<void> _sendQuickPrompt(AssistantQuickPrompt prompt) async {
    await ref.read(assistantChatProvider.notifier).sendQuestion(
          prompt.question,
          serviceId: prompt.serviceId,
        );
    _scrollToBottom();
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_scrollController.hasClients) {
        return;
      }
      _scrollController.animateTo(
        _scrollController.position.maxScrollExtent,
        duration: const Duration(milliseconds: 200),
        curve: Curves.easeOut,
      );
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final settings = ref.watch(accessibilitySettingsProvider);
    final chatState = ref.watch(assistantChatProvider);
    final repo = ref.watch(assistantRepositoryProvider);
    final prompts = _quickPrompts(l10n);
    final isDark = theme.brightness == Brightness.dark;

    return Scaffold(
      body: Column(
        children: [
          _AssistantHeader(
            title: l10n.homeAskGovAi,
            subtitle: l10n.govAiSubtitle,
            languageBadge: settings.language.shortBadge,
            languageSemantics: l10n.languageLabel,
            clearTooltip: l10n.govAiClearChat,
            hasMessages: chatState.messages.isNotEmpty,
            isDark: isDark,
            onCycleLanguage: () => ref
                .read(accessibilitySettingsProvider.notifier)
                .cycleLanguage(),
            onClear: () =>
                ref.read(assistantChatProvider.notifier).clearConversation(),
          ),
          Align(
            alignment: Alignment.centerRight,
            child: TextButton.icon(
              onPressed: () => context.push('/voice'),
              icon: const Icon(Icons.mic),
              label: const Text('Ask by voice'),
            ),
          ),
          Expanded(
            child: ListView(
              controller: _scrollController,
              padding: const EdgeInsets.fromLTRB(
                AppConstants.pagePadding,
                AppConstants.spaceMd,
                AppConstants.pagePadding,
                AppConstants.spaceMd,
              ),
              children: [
                if (!repo.isLiveBackend) ...[
                  GovSaviStatusBadge.warning(
                    label: l10n.govAiSimulatedBadge,
                  ),
                  const SizedBox(height: AppConstants.spaceSm),
                ],
                _QuickPromptsBar(
                  prompts: prompts,
                  enabled: !chatState.isLoading,
                  onTapPrompt: _sendQuickPrompt,
                ),
                const SizedBox(height: AppConstants.spaceMd),
                if (chatState.messages.isEmpty)
                  _AssistantWelcomeCard(
                    title: l10n.govAiWelcomeCardTitle,
                    body: l10n.govAiWelcomeCardBody,
                    privacyReminder: l10n.govAiPrivacyReminder,
                  ),
                for (final msg in chatState.messages) ...[
                  if (msg.isUser)
                    _UserBubble(text: msg.text)
                  else
                    _AssistantAnswerBlock(
                      message: msg,
                      l10n: l10n,
                      isLoading: chatState.isLoading,
                      onOpenService: (serviceId) =>
                          context.push('/services/$serviceId'),
                      onExplainSimply: (serviceTitle, serviceId) {
                        ref.read(assistantChatProvider.notifier).sendQuestion(
                              '${l10n.govAiExplainSimply}: $serviceTitle',
                              serviceId: serviceId,
                            );
                        _scrollToBottom();
                      },
                    ),
                  const SizedBox(height: AppConstants.spaceMd),
                ],
                if (chatState.isLoading) ...[
                  _LoadingBubble(label: l10n.govAiThinking),
                  const SizedBox(height: AppConstants.spaceMd),
                ],
                if (chatState.errorKind != null) ...[
                  _ErrorRetryCard(
                    message: switch (chatState.errorKind!) {
                      AssistantErrorKind.connection =>
                        l10n.govAiConnectionError,
                      AssistantErrorKind.rateLimited => l10n.govAiRateLimited,
                      AssistantErrorKind.request => l10n.govAiRequestError,
                    },
                    retryLabel: l10n.retry,
                    onRetry: () => ref
                        .read(assistantChatProvider.notifier)
                        .retryLastQuestion(),
                  ),
                ],
              ],
            ),
          ),
          _ComposerBar(
            controller: _inputController,
            hintText: l10n.govAiInputHint,
            sendLabel: l10n.govAiSendLabel,
            enabled: !chatState.isLoading,
            onSend: _submitCurrentInput,
          ),
        ],
      ),
    );
  }
}

class _AssistantHeader extends StatelessWidget {
  const _AssistantHeader({
    required this.title,
    required this.subtitle,
    required this.languageBadge,
    required this.languageSemantics,
    required this.clearTooltip,
    required this.hasMessages,
    required this.isDark,
    required this.onCycleLanguage,
    required this.onClear,
  });

  final String title;
  final String subtitle;
  final String languageBadge;
  final String languageSemantics;
  final String clearTooltip;
  final bool hasMessages;
  final bool isDark;
  final VoidCallback onCycleLanguage;
  final VoidCallback onClear;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final headerBg = isDark ? GovSaviColors.darkSurface : GovSaviColors.primary;
    final headerFg =
        isDark ? GovSaviColors.darkOnSurface : GovSaviColors.onPrimary;
    final subFg =
        isDark ? GovSaviColors.darkOnSurfaceVariant : GovSaviColors.tintLight;
    final chipBg =
        isDark ? GovSaviColors.darkRaised : GovSaviColors.primaryDark;

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(
        AppConstants.pagePadding,
        AppConstants.spaceMd,
        AppConstants.pagePadding,
        AppConstants.spaceMd,
      ),
      color: headerBg,
      child: SafeArea(
        bottom: false,
        child: Row(
          children: [
            Container(
              width: 44,
              height: 44,
              decoration: BoxDecoration(
                color: chipBg,
                borderRadius: BorderRadius.circular(AppConstants.radiusMd),
                border: Border.all(
                  color: GovSaviColors.goldAccent.withValues(alpha: 0.4),
                ),
              ),
              child: const Icon(
                Icons.smart_toy_outlined,
                color: GovSaviColors.goldAccent,
              ),
            ),
            const SizedBox(width: AppConstants.spaceSm),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style:
                        theme.textTheme.titleLarge?.copyWith(color: headerFg),
                  ),
                  Text(
                    subtitle,
                    style: theme.textTheme.bodySmall?.copyWith(color: subFg),
                  ),
                ],
              ),
            ),
            if (hasMessages)
              IconButton(
                tooltip: clearTooltip,
                constraints: const BoxConstraints(
                  minWidth: AppConstants.minTouchTarget,
                  minHeight: AppConstants.minTouchTarget,
                ),
                onPressed: onClear,
                icon: Icon(Icons.delete_sweep_outlined, color: headerFg),
              ),
            Semantics(
              button: true,
              label: languageSemantics,
              child: ActionChip(
                backgroundColor: chipBg,
                side: const BorderSide(color: GovSaviColors.goldAccent),
                label: Text(
                  languageBadge,
                  style: TextStyle(
                    color: headerFg,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                onPressed: onCycleLanguage,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _QuickPromptsBar extends StatelessWidget {
  const _QuickPromptsBar({
    required this.prompts,
    required this.enabled,
    required this.onTapPrompt,
  });

  final List<AssistantQuickPrompt> prompts;
  final bool enabled;
  final ValueChanged<AssistantQuickPrompt> onTapPrompt;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: AppConstants.minTouchTarget,
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        itemCount: prompts.length,
        separatorBuilder: (_, __) =>
            const SizedBox(width: AppConstants.spaceSm),
        itemBuilder: (context, index) {
          final prompt = prompts[index];
          return ActionChip(
            label: Text(prompt.label),
            onPressed: enabled ? () => onTapPrompt(prompt) : null,
          );
        },
      ),
    );
  }
}

class _AssistantWelcomeCard extends StatelessWidget {
  const _AssistantWelcomeCard({
    required this.title,
    required this.body,
    required this.privacyReminder,
  });

  final String title;
  final String body;
  final String privacyReminder;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return GovSaviCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: theme.textTheme.titleLarge),
          const SizedBox(height: AppConstants.spaceSm),
          Text(body, style: theme.textTheme.bodyMedium),
          const SizedBox(height: AppConstants.spaceMd),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(Icons.privacy_tip_outlined, size: 20),
              const SizedBox(width: AppConstants.spaceSm),
              Expanded(
                child: Text(
                  privacyReminder,
                  style: theme.textTheme.bodySmall,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _UserBubble extends StatelessWidget {
  const _UserBubble({required this.text});

  final String text;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isDark = theme.brightness == Brightness.dark;
    final bubbleColor =
        isDark ? GovSaviColors.darkRaised : GovSaviColors.primary;
    final textColor =
        isDark ? GovSaviColors.darkOnSurface : GovSaviColors.onPrimary;

    return Align(
      alignment: Alignment.centerRight,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 300),
        child: Container(
          padding: const EdgeInsets.symmetric(
            horizontal: AppConstants.spaceMd,
            vertical: 12,
          ),
          decoration: BoxDecoration(
            color: bubbleColor,
            borderRadius: const BorderRadius.only(
              topLeft: Radius.circular(AppConstants.radiusLg),
              topRight: Radius.circular(AppConstants.radiusLg),
              bottomLeft: Radius.circular(AppConstants.radiusLg),
              bottomRight: Radius.circular(AppConstants.spaceXs),
            ),
          ),
          child: Text(
            text,
            style: theme.textTheme.bodyMedium?.copyWith(color: textColor),
          ),
        ),
      ),
    );
  }
}

class _AssistantAnswerBlock extends StatelessWidget {
  const _AssistantAnswerBlock({
    required this.message,
    required this.l10n,
    required this.isLoading,
    required this.onOpenService,
    required this.onExplainSimply,
  });

  final AssistantMessage message;
  final AppLocalizations l10n;
  final bool isLoading;
  final ValueChanged<String> onOpenService;
  final void Function(String serviceTitle, String serviceId) onExplainSimply;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final answer = message.answer;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        GovSaviCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (answer?.status ==
                  AssistantAnswerStatus.sensitiveInputRejected) ...[
                GovSaviStatusBadge.error(
                  label: l10n.govAiPrivacyBlockedLabel,
                ),
                const SizedBox(height: AppConstants.spaceSm),
              ],
              if (answer != null &&
                  (answer.isDemonstration ||
                      answer.status ==
                          AssistantAnswerStatus.syntheticDemonstration)) ...[
                GovSaviStatusBadge.warning(
                  label: l10n.govAiDemoAnswerBadge,
                ),
                const SizedBox(height: AppConstants.spaceSm),
              ],
              Text(message.text, style: theme.textTheme.bodyMedium),
              if (answer != null && answer.citations.isNotEmpty) ...[
                const SizedBox(height: AppConstants.spaceMd),
                const Divider(height: 1),
                const SizedBox(height: AppConstants.spaceSm),
                Text(
                  l10n.govAiSourcesLabel,
                  style: theme.textTheme.labelMedium,
                ),
                const SizedBox(height: AppConstants.spaceXs),
                for (final citation in answer.citations)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 4),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Icon(Icons.menu_book_outlined, size: 16),
                        const SizedBox(width: 6),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                '${citation.sourceTitle} (${citation.verificationDate})',
                                style: theme.textTheme.bodySmall,
                              ),
                              if (citation.sourceUrl.isNotEmpty)
                                SelectableText(
                                  citation.sourceUrl,
                                  style: theme.textTheme.bodySmall,
                                ),
                              if (citation.isSyntheticDemo)
                                Text(
                                  l10n.govAiSyntheticCitationBadge,
                                  style: theme.textTheme.labelSmall,
                                ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
              ],
              if (answer != null && answer.limitations.isNotEmpty) ...[
                const SizedBox(height: AppConstants.spaceSm),
                for (final limit in answer.limitations)
                  Text(
                    limit,
                    style: theme.textTheme.bodySmall,
                  ),
              ],
            ],
          ),
        ),
        if (answer != null &&
            (answer.status == AssistantAnswerStatus.groundedAnswer ||
                answer.status ==
                    AssistantAnswerStatus.syntheticDemonstration) &&
            answer.suggestedServiceId != null) ...[
          const SizedBox(height: AppConstants.spaceSm),
          if (answer.suggestedServiceTitle != null)
            _RecommendedServiceCard(
              serviceId: answer.suggestedServiceId!,
              serviceTitle: answer.suggestedServiceTitle!,
              departmentName: answer.suggestedDepartment ?? '',
              isFree: answer.isFreeService,
              l10n: l10n,
              isLoading: isLoading,
              onOpenService: () => onOpenService(answer.suggestedServiceId!),
              onExplainSimply: () => onExplainSimply(
                answer.suggestedServiceTitle!,
                answer.suggestedServiceId!,
              ),
            )
          else
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: ElevatedButton.icon(
                onPressed: () => onOpenService(answer.suggestedServiceId!),
                icon: const Icon(Icons.arrow_forward_rounded),
                label: Text(l10n.govAiOpenService),
              ),
            ),
        ],
      ],
    );
  }
}

class _RecommendedServiceCard extends StatelessWidget {
  const _RecommendedServiceCard({
    required this.serviceId,
    required this.serviceTitle,
    required this.departmentName,
    required this.isFree,
    required this.l10n,
    required this.isLoading,
    required this.onOpenService,
    required this.onExplainSimply,
  });

  final String serviceId;
  final String serviceTitle;
  final String departmentName;
  final bool? isFree;
  final AppLocalizations l10n;
  final bool isLoading;
  final VoidCallback onOpenService;
  final VoidCallback onExplainSimply;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return GovSaviCard(
      borderColor: theme.colorScheme.primary,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (departmentName.isNotEmpty)
                      Text(departmentName, style: theme.textTheme.bodySmall),
                    Text(serviceTitle, style: theme.textTheme.titleMedium),
                  ],
                ),
              ),
              if (isFree != null)
                GovSaviStatusBadge.verified(
                  label: isFree! ? l10n.servicesFree : l10n.servicesFeeApplied,
                ),
            ],
          ),
          const SizedBox(height: AppConstants.spaceMd),
          Wrap(
            spacing: AppConstants.spaceSm,
            runSpacing: AppConstants.spaceSm,
            children: [
              ElevatedButton.icon(
                onPressed: onOpenService,
                icon: const Icon(Icons.arrow_forward_rounded),
                label: Text(l10n.govAiOpenService),
              ),
              OutlinedButton(
                onPressed: isLoading ? null : onExplainSimply,
                child: Text(l10n.govAiExplainSimply),
              ),
            ],
          ),
          const SizedBox(height: AppConstants.spaceSm),
          Text(
            l10n.govAiGuidingDisclaimer,
            style: theme.textTheme.bodySmall,
          ),
        ],
      ),
    );
  }
}

class _LoadingBubble extends StatelessWidget {
  const _LoadingBubble({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    return GovSaviCard(
      child: Row(
        children: [
          const SizedBox(
            width: 20,
            height: 20,
            child: CircularProgressIndicator(strokeWidth: 2.5),
          ),
          const SizedBox(width: AppConstants.spaceMd),
          Expanded(
            child: Text(label, style: Theme.of(context).textTheme.bodyMedium),
          ),
        ],
      ),
    );
  }
}

class _ErrorRetryCard extends StatelessWidget {
  const _ErrorRetryCard({
    required this.message,
    required this.retryLabel,
    required this.onRetry,
  });

  final String message;
  final String retryLabel;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return GovSaviCard(
      borderColor: GovSaviColors.error,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          GovSaviStatusBadge.error(label: message),
          const SizedBox(height: AppConstants.spaceSm),
          OutlinedButton.icon(
            onPressed: onRetry,
            icon: const Icon(Icons.refresh_rounded),
            label: Text(retryLabel),
          ),
        ],
      ),
    );
  }
}

class _ComposerBar extends StatelessWidget {
  const _ComposerBar({
    required this.controller,
    required this.hintText,
    required this.sendLabel,
    required this.enabled,
    required this.onSend,
  });

  final TextEditingController controller;
  final String hintText;
  final String sendLabel;
  final bool enabled;
  final VoidCallback onSend;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Container(
      padding: const EdgeInsets.fromLTRB(
        AppConstants.pagePadding,
        AppConstants.spaceSm,
        AppConstants.pagePadding,
        AppConstants.spaceSm,
      ),
      decoration: BoxDecoration(
        color: theme.scaffoldBackgroundColor,
        border: Border(
          top: BorderSide(color: theme.colorScheme.outlineVariant),
        ),
      ),
      child: Row(
        children: [
          Expanded(
            child: TextField(
              controller: controller,
              enabled: enabled,
              textInputAction: TextInputAction.send,
              onSubmitted: (_) => onSend(),
              decoration: InputDecoration(
                hintText: hintText,
              ),
            ),
          ),
          const SizedBox(width: AppConstants.spaceSm),
          Semantics(
            button: true,
            label: sendLabel,
            child: IconButton.filled(
              tooltip: sendLabel,
              constraints: const BoxConstraints(
                minWidth: AppConstants.minTouchTarget,
                minHeight: AppConstants.minTouchTarget,
              ),
              onPressed: enabled ? onSend : null,
              icon: const Icon(Icons.send_rounded),
            ),
          ),
        ],
      ),
    );
  }
}
