import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/assistant/assistant_models.dart';
import 'package:govsavi_mobile/features/assistant/assistant_repository.dart';

@immutable
class AssistantChatState {
  const AssistantChatState({
    this.messages = const <AssistantMessage>[],
    this.isLoading = false,
    this.errorKind,
    this.lastFailedQuestion,
    this.lastFailedServiceId,
  });

  final List<AssistantMessage> messages;
  final bool isLoading;
  final AssistantErrorKind? errorKind;
  final String? lastFailedQuestion;
  final String? lastFailedServiceId;

  AssistantChatState copyWith({
    List<AssistantMessage>? messages,
    bool? isLoading,
    AssistantErrorKind? errorKind,
    bool clearError = false,
    String? lastFailedQuestion,
    String? lastFailedServiceId,
  }) {
    return AssistantChatState(
      messages: messages ?? this.messages,
      isLoading: isLoading ?? this.isLoading,
      errorKind: clearError ? null : (errorKind ?? this.errorKind),
      lastFailedQuestion:
          clearError ? null : (lastFailedQuestion ?? this.lastFailedQuestion),
      lastFailedServiceId:
          clearError ? null : (lastFailedServiceId ?? this.lastFailedServiceId),
    );
  }
}

enum AssistantErrorKind { connection, rateLimited, request }

class AssistantChatNotifier extends Notifier<AssistantChatState> {
  int _counter = 0;
  int _conversationVersion = 0;

  @override
  AssistantChatState build() => const AssistantChatState();

  String _nextId(String prefix) {
    _counter += 1;
    return '${prefix}_$_counter';
  }

  Future<void> sendQuestion(
    String rawQuestion, {
    String? serviceId,
    bool appendUserMessage = true,
  }) async {
    final trimmed = rawQuestion.trim();
    if (trimmed.isEmpty || state.isLoading) {
      return;
    }

    final language = ref.read(accessibilitySettingsProvider).language.code;
    final refusal = AssistantInputPrivacyGuard.refusalFor(trimmed, language);
    if (refusal != null) {
      final messages = List<AssistantMessage>.of(state.messages)
        ..add(
          AssistantMessage(
            id: _nextId('ai'),
            isUser: false,
            text: refusal.answer,
            createdAt: DateTime.now(),
            answer: refusal,
          ),
        );
      state = state.copyWith(
        messages: messages,
        isLoading: false,
        clearError: true,
      );
      return;
    }

    final updatedMessages = List<AssistantMessage>.of(state.messages);
    String? userMessageId;
    if (appendUserMessage) {
      final newMessageId = _nextId('user');
      userMessageId = newMessageId;
      updatedMessages.add(
        AssistantMessage(
          id: newMessageId,
          isUser: true,
          text: trimmed,
          createdAt: DateTime.now(),
        ),
      );
    } else {
      for (final message in updatedMessages.reversed) {
        if (message.isUser && message.text == trimmed) {
          userMessageId = message.id;
          break;
        }
      }
    }

    state = state.copyWith(
      messages: updatedMessages,
      isLoading: true,
      clearError: true,
    );

    final repo = ref.read(assistantRepositoryProvider);
    final conversationVersion = _conversationVersion;

    try {
      final answer = await repo.askQuestion(
        question: trimmed,
        preferredLanguage: language,
        serviceId: serviceId,
      );
      if (conversationVersion != _conversationVersion) return;
      final withAnswer = List<AssistantMessage>.of(state.messages)
        ..removeWhere((message) =>
            answer.status == AssistantAnswerStatus.sensitiveInputRejected &&
            message.id == userMessageId)
        ..add(
          AssistantMessage(
            id: _nextId('ai'),
            isUser: false,
            text: answer.answer,
            createdAt: DateTime.now(),
            answer: answer,
          ),
        );
      state = state.copyWith(
        messages: withAnswer,
        isLoading: false,
        clearError: true,
      );
    } on AppException catch (e) {
      if (conversationVersion != _conversationVersion) return;
      state = state.copyWith(
        isLoading: false,
        errorKind: e.isRateLimited
            ? AssistantErrorKind.rateLimited
            : e.isOfflineOrUnavailable
                ? AssistantErrorKind.connection
                : AssistantErrorKind.request,
        lastFailedQuestion: trimmed,
        lastFailedServiceId: serviceId,
      );
    } catch (_) {
      if (conversationVersion != _conversationVersion) return;
      state = state.copyWith(
        isLoading: false,
        errorKind: AssistantErrorKind.request,
        lastFailedQuestion: trimmed,
        lastFailedServiceId: serviceId,
      );
    }
  }

  Future<void> retryLastQuestion() async {
    final failed = state.lastFailedQuestion;
    if (failed == null || failed.isEmpty) {
      return;
    }
    await sendQuestion(
      failed,
      serviceId: state.lastFailedServiceId,
      appendUserMessage: false,
    );
  }

  void clearConversation() {
    _conversationVersion += 1;
    state = const AssistantChatState();
  }
}

final assistantChatProvider =
    NotifierProvider<AssistantChatNotifier, AssistantChatState>(
  AssistantChatNotifier.new,
);
