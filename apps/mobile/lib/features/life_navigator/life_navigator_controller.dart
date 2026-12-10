import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/life_navigator/life_navigator_models.dart';
import 'package:govsavi_mobile/features/life_navigator/life_navigator_repository.dart';

enum LifeNavigatorErrorKind {
  none,
  offline,
  loadEvents,
  loadGuidance,
  detect,
}

@immutable
class LifeNavigatorState {
  const LifeNavigatorState({
    this.events = const <LifeEventModel>[],
    this.selectedEventId,
    this.clarificationAnswers = const <String, String>{},
    this.guidance,
    this.isLoadingEvents = false,
    this.isLoadingGuidance = false,
    this.errorKind = LifeNavigatorErrorKind.none,
    this.activeDescriptionQuery = '',
    this.lastFailedAction = LifeNavigatorAction.loadEvents,
  });

  final List<LifeEventModel> events;
  final String? selectedEventId;
  final Map<String, String> clarificationAnswers;
  final LifeNavigatorGuidanceResult? guidance;
  final bool isLoadingEvents;
  final bool isLoadingGuidance;
  final LifeNavigatorErrorKind errorKind;
  final String activeDescriptionQuery;
  final LifeNavigatorAction lastFailedAction;

  bool get hasError => errorKind != LifeNavigatorErrorKind.none;

  LifeEventModel? get selectedEvent {
    final id = selectedEventId;
    if (id == null) {
      return null;
    }
    for (final event in events) {
      if (event.eventId == id) {
        return event;
      }
    }
    return null;
  }

  LifeNavigatorState copyWith({
    List<LifeEventModel>? events,
    String? selectedEventId,
    bool clearSelectedEvent = false,
    Map<String, String>? clarificationAnswers,
    LifeNavigatorGuidanceResult? guidance,
    bool clearGuidance = false,
    bool? isLoadingEvents,
    bool? isLoadingGuidance,
    LifeNavigatorErrorKind? errorKind,
    String? activeDescriptionQuery,
    LifeNavigatorAction? lastFailedAction,
  }) {
    return LifeNavigatorState(
      events: events ?? this.events,
      selectedEventId:
          clearSelectedEvent ? null : (selectedEventId ?? this.selectedEventId),
      clarificationAnswers: clarificationAnswers ?? this.clarificationAnswers,
      guidance: clearGuidance ? null : (guidance ?? this.guidance),
      isLoadingEvents: isLoadingEvents ?? this.isLoadingEvents,
      isLoadingGuidance: isLoadingGuidance ?? this.isLoadingGuidance,
      errorKind: errorKind ?? this.errorKind,
      activeDescriptionQuery:
          activeDescriptionQuery ?? this.activeDescriptionQuery,
      lastFailedAction: lastFailedAction ?? this.lastFailedAction,
    );
  }
}

enum LifeNavigatorAction {
  loadEvents,
  selectEvent,
  detectDescription,
}

class LifeNavigatorNotifier extends Notifier<LifeNavigatorState> {
  int _eventsRequestSeq = 0;
  int _guidanceRequestSeq = 0;

  @override
  LifeNavigatorState build() => const LifeNavigatorState();

  Future<void> loadInitial() async {
    final seq = ++_eventsRequestSeq;
    final guidanceSeq = ++_guidanceRequestSeq;
    state = state.copyWith(
      isLoadingEvents: true,
      isLoadingGuidance: true,
      errorKind: LifeNavigatorErrorKind.none,
      lastFailedAction: LifeNavigatorAction.loadEvents,
    );

    final lang = ref.read(accessibilitySettingsProvider).language.code;
    final repo = ref.read(lifeNavigatorRepositoryProvider);

    try {
      final events = await repo.listEvents(lang: lang);
      if (seq != _eventsRequestSeq) {
        return;
      }
      final targetEventId = state.selectedEventId ??
          (events.isNotEmpty ? events.first.eventId : null);
      state = state.copyWith(
        events: events,
        selectedEventId: targetEventId,
        isLoadingEvents: false,
      );
      if (state.activeDescriptionQuery.isNotEmpty) {
        await detectFromDescription(state.activeDescriptionQuery);
      } else if (targetEventId != null) {
        await selectEvent(targetEventId);
      } else if (guidanceSeq == _guidanceRequestSeq) {
        state = state.copyWith(isLoadingGuidance: false);
      }
    } on AppException catch (e) {
      if (seq != _eventsRequestSeq) {
        return;
      }
      state = state.copyWith(
        isLoadingEvents: false,
        isLoadingGuidance: false,
        errorKind: e.isOfflineOrUnavailable
            ? LifeNavigatorErrorKind.offline
            : LifeNavigatorErrorKind.loadEvents,
        lastFailedAction: LifeNavigatorAction.loadEvents,
      );
    } catch (_) {
      if (seq != _eventsRequestSeq) {
        return;
      }
      state = state.copyWith(
        isLoadingEvents: false,
        isLoadingGuidance: false,
        errorKind: LifeNavigatorErrorKind.loadEvents,
        lastFailedAction: LifeNavigatorAction.loadEvents,
      );
    }
  }

  Future<void> selectEvent(String eventId) async {
    final seq = ++_guidanceRequestSeq;
    state = state.copyWith(
      selectedEventId: eventId,
      activeDescriptionQuery: '',
      isLoadingGuidance: true,
      errorKind: LifeNavigatorErrorKind.none,
      lastFailedAction: LifeNavigatorAction.selectEvent,
    );

    final lang = ref.read(accessibilitySettingsProvider).language.code;
    final repo = ref.read(lifeNavigatorRepositoryProvider);

    try {
      final result = await repo.getGuidanceForEvent(
        eventId: eventId,
        lang: lang,
        clarifications: state.clarificationAnswers,
      );
      if (seq != _guidanceRequestSeq) {
        return;
      }
      state = state.copyWith(
        guidance: result,
        isLoadingGuidance: false,
        errorKind: LifeNavigatorErrorKind.none,
      );
    } on AppException catch (e) {
      if (seq != _guidanceRequestSeq) {
        return;
      }
      state = state.copyWith(
        isLoadingGuidance: false,
        errorKind: e.isOfflineOrUnavailable
            ? LifeNavigatorErrorKind.offline
            : LifeNavigatorErrorKind.loadGuidance,
        lastFailedAction: LifeNavigatorAction.selectEvent,
      );
    } catch (_) {
      if (seq != _guidanceRequestSeq) {
        return;
      }
      state = state.copyWith(
        isLoadingGuidance: false,
        errorKind: LifeNavigatorErrorKind.loadGuidance,
        lastFailedAction: LifeNavigatorAction.selectEvent,
      );
    }
  }

  Future<void> answerClarification(String questionId, String optionId) async {
    final nextAnswers = Map<String, String>.from(state.clarificationAnswers)
      ..[questionId] = optionId;
    state = state.copyWith(clarificationAnswers: nextAnswers);
    final eventId = state.selectedEventId;
    if (eventId != null) {
      await selectEvent(eventId);
    }
  }

  Future<void> detectFromDescription(String rawQuery) async {
    final trimmed = rawQuery.trim();
    if (trimmed.isEmpty) {
      return;
    }

    final lang = ref.read(accessibilitySettingsProvider).language.code;
    if (LifeNavigatorPrivacyGuard.containsSensitiveInput(trimmed)) {
      ++_guidanceRequestSeq;
      state = state.copyWith(
        activeDescriptionQuery: '',
        clearSelectedEvent: true,
        guidance: LifeNavigatorPrivacyGuard.privacyBlockedGuidance(lang),
        isLoadingGuidance: false,
        errorKind: LifeNavigatorErrorKind.none,
      );
      return;
    }

    final seq = ++_guidanceRequestSeq;
    state = state.copyWith(
      activeDescriptionQuery: trimmed,
      clearSelectedEvent: true,
      isLoadingGuidance: true,
      errorKind: LifeNavigatorErrorKind.none,
      lastFailedAction: LifeNavigatorAction.detectDescription,
    );

    final repo = ref.read(lifeNavigatorRepositoryProvider);

    try {
      final result = await repo.detectLifeEvents(query: trimmed, lang: lang);
      if (seq != _guidanceRequestSeq) {
        return;
      }
      final matchedId = result.matchedEvents.isNotEmpty
          ? result.matchedEvents.first.eventId
          : null;
      state = state.copyWith(
        guidance: result,
        selectedEventId: matchedId,
        clearSelectedEvent: matchedId == null,
        isLoadingGuidance: false,
        errorKind: LifeNavigatorErrorKind.none,
      );
    } on AppException catch (e) {
      if (seq != _guidanceRequestSeq) {
        return;
      }
      state = state.copyWith(
        isLoadingGuidance: false,
        errorKind: e.isOfflineOrUnavailable
            ? LifeNavigatorErrorKind.offline
            : LifeNavigatorErrorKind.detect,
        lastFailedAction: LifeNavigatorAction.detectDescription,
      );
    } catch (_) {
      if (seq != _guidanceRequestSeq) {
        return;
      }
      state = state.copyWith(
        isLoadingGuidance: false,
        errorKind: LifeNavigatorErrorKind.detect,
        lastFailedAction: LifeNavigatorAction.detectDescription,
      );
    }
  }

  Future<void> resetToDefaultEvents() async {
    state = state.copyWith(
      activeDescriptionQuery: '',
      clarificationAnswers: const <String, String>{},
      errorKind: LifeNavigatorErrorKind.none,
    );
    if (state.events.isEmpty) {
      await loadInitial();
    } else {
      await selectEvent(state.events.first.eventId);
    }
  }

  Future<void> retryLastAction() async {
    switch (state.lastFailedAction) {
      case LifeNavigatorAction.loadEvents:
        await loadInitial();
      case LifeNavigatorAction.selectEvent:
        final id = state.selectedEventId ??
            (state.events.isNotEmpty ? state.events.first.eventId : null);
        if (id != null) {
          await selectEvent(id);
        } else {
          await loadInitial();
        }
      case LifeNavigatorAction.detectDescription:
        if (state.activeDescriptionQuery.isNotEmpty) {
          await detectFromDescription(state.activeDescriptionQuery);
        } else {
          await loadInitial();
        }
    }
  }
}

final lifeNavigatorProvider =
    NotifierProvider<LifeNavigatorNotifier, LifeNavigatorState>(
  LifeNavigatorNotifier.new,
);
