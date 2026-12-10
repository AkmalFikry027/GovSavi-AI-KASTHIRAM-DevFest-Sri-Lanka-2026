import 'dart:async';
import 'dart:convert';
import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/applications/application_models.dart';
import 'package:govsavi_mobile/features/authentication/firebase_auth_gateway.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

class ApplicationRepository {
  const ApplicationRepository(this._client);
  final GovSaviApiClient _client;

  Future<List<FormTemplateModel>> listTemplates(String serviceId) async =>
      (await _client.getListJson('/forms/templates', queryParameters: {
        'service_id': serviceId,
      }))
          .map(FormTemplateModel.fromJson)
          .toList(growable: false);

  Future<FormTemplateModel> getTemplate(String id, int version) async =>
      FormTemplateModel.fromJson(
        await _client.getJson('/forms/templates/$id/$version'),
      );

  Future<FormValidationModel> validateForm(
    String templateId,
    int version,
    String language,
    Map<String, dynamic> values,
  ) async =>
      FormValidationModel.fromJson(await _client.postJson(
        '/forms/templates/$templateId/$version/validate',
        body: {'language': language, 'values': values},
      ));

  Future<List<ApplicationDraftModel>> listDrafts() async =>
      (await _client.getListJson('/applications/drafts', authenticated: true))
          .map(ApplicationDraftModel.fromJson)
          .toList(growable: false);

  Future<ApplicationDraftModel> getDraft(String draftId) async =>
      ApplicationDraftModel.fromJson(await _client.getJson(
        '/applications/drafts/$draftId',
        authenticated: true,
      ));

  Future<ApplicationDraftModel> createDraft({
    required String templateId,
    required int templateVersion,
    required String language,
  }) async =>
      ApplicationDraftModel.fromJson(await _client.postJson(
        '/applications/drafts',
        authenticated: true,
        body: {
          'template_id': templateId,
          'template_version': templateVersion,
          'language': language,
          'answers': <String, dynamic>{},
        },
      ));

  Future<ApplicationDraftModel> updateDraft({
    required String draftId,
    required int expectedVersion,
    required Map<String, dynamic> answers,
    String? status,
  }) async =>
      ApplicationDraftModel.fromJson(await _client.patchJson(
        '/applications/drafts/$draftId',
        authenticated: true,
        body: {
          'expected_version': expectedVersion,
          'answers': answers,
          if (status != null) 'status': status,
        },
      ));

  Future<void> deleteDraft(String draftId, int expectedVersion) async {
    await _client.deleteJson(
      '/applications/drafts/$draftId',
      authenticated: true,
      body: {'expected_version': expectedVersion},
    );
  }

  Future<Map<String, dynamic>> syncDraft({
    required String draftId,
    required int expectedVersion,
    required Map<String, dynamic> answers,
    String? status,
  }) =>
      _client.postJson(
        '/applications/drafts/$draftId/sync',
        authenticated: true,
        body: {
          'expected_version': expectedVersion,
          'answers': answers,
          if (status != null) 'status': status,
        },
      );

  Future<DocumentChecklistModel> getChecklist(String draftId) async =>
      DocumentChecklistModel.fromJson(await _client.getJson(
        '/applications/drafts/$draftId/documents',
        authenticated: true,
      ));

  Future<ApplicationDraftModel> markDocument({
    required String draftId,
    required String documentId,
    required int expectedVersion,
    required String status,
  }) async =>
      ApplicationDraftModel.fromJson(await _client.patchJson(
        '/applications/drafts/$draftId/documents/$documentId',
        authenticated: true,
        body: {'expected_version': expectedVersion, 'status': status},
      ));

  Future<ApplicationDraftModel> correctSyntheticSample({
    required String draftId,
    required String documentId,
    required int expectedVersion,
    required String referenceId,
    required Map<String, String> corrections,
  }) async =>
      ApplicationDraftModel.fromJson(await _client.patchJson(
        '/applications/drafts/$draftId/documents/$documentId/corrections',
        authenticated: true,
        body: {
          'expected_version': expectedVersion,
          'reference_id': referenceId,
          'corrections': corrections,
        },
      ));

  Future<ApplicationDraftModel> addSyntheticSample({
    required String draftId,
    required String documentId,
    required int expectedVersion,
  }) async {
    final result = await _client.postJson(
      '/applications/drafts/$draftId/documents/$documentId/synthetic-sample',
      authenticated: true,
      body: {'expected_version': expectedVersion},
    );
    return getDraft(_string(result['draft_id']));
  }

  Future<ApplicationReviewModel> getReview(String draftId) async =>
      ApplicationReviewModel.fromJson(await _client.getJson(
        '/applications/drafts/$draftId/review',
        authenticated: true,
      ));

  Future<Map<String, dynamic>> confirmReview({
    required String draftId,
    required int expectedVersion,
  }) async =>
      _client.postJson(
        '/applications/drafts/$draftId/review/confirm',
        authenticated: true,
        body: {
          'expected_version': expectedVersion,
          'citizen_confirmed': true,
        },
      );

  Future<TrackingItemModel> submit({
    required String draftId,
    required int expectedVersion,
    required String idempotencyKey,
  }) async =>
      TrackingItemModel.fromJson(await _client.postJson(
        '/applications/drafts/$draftId/simulated-submission',
        authenticated: true,
        body: {
          'expected_version': expectedVersion,
          'idempotency_key': idempotencyKey,
        },
      ));

  Future<List<TrackingItemModel>> listSubmissions() async => (await _client
          .getListJson('/applications/submissions', authenticated: true))
      .map(TrackingItemModel.fromJson)
      .toList(growable: false);

  Future<TrackingItemModel> getSubmission(String draftId) async =>
      TrackingItemModel.fromJson(await _client.getJson(
        '/applications/submissions/$draftId',
        authenticated: true,
      ));

  Future<TrackingItemModel> cancelSubmission({
    required String draftId,
    required int expectedVersion,
  }) async =>
      TrackingItemModel.fromJson(await _client.postJson(
        '/applications/submissions/$draftId/cancel',
        authenticated: true,
        body: {'expected_version': expectedVersion},
      ));

  Future<WalletModel> getWallet(String language) async =>
      WalletModel.fromJson(await _client.getJson(
        '/wallet',
        authenticated: true,
        queryParameters: {'lang': language},
      ));

  Future<void> removeWalletDocument(
      WalletDocumentModel document, int version) async {
    await _client.deleteJson(
      '/wallet/documents/${document.draftId}/${document.documentId}/${document.referenceId}',
      authenticated: true,
      queryParameters: {'expected_version': '$version'},
    );
  }

  Future<NotificationListModel> listNotifications(String language) async =>
      NotificationListModel.fromJson(await _client.getJson(
        '/notifications',
        authenticated: true,
        queryParameters: {'lang': language, 'limit': '100', 'offset': '0'},
      ));

  Future<NotificationPreferencesModel> getNotificationPreferences() async =>
      NotificationPreferencesModel.fromJson(await _client.getJson(
        '/notifications/preferences',
        authenticated: true,
      ));

  Future<NotificationPreferencesModel> updateNotificationPreferences({
    required int expectedVersion,
    required bool inAppEnabled,
    required bool applicationUpdates,
  }) async =>
      NotificationPreferencesModel.fromJson(await _client.patchJson(
        '/notifications/preferences',
        authenticated: true,
        body: {
          'expected_version': expectedVersion,
          'in_app_enabled': inAppEnabled,
          'application_updates': applicationUpdates,
        },
      ));

  Future<void> markNotificationRead(String notificationId) async {
    await _client.postEmptyJson(
      '/notifications/$notificationId/read',
      authenticated: true,
    );
  }

  Future<List<SavedJourneyModel>> listSavedJourneys() async =>
      (await _client.getListJson('/journeys', authenticated: true))
          .map(SavedJourneyModel.fromJson)
          .toList(growable: false);

  Future<SavedJourneyModel> saveJourney({
    required String serviceId,
    required String language,
  }) async =>
      SavedJourneyModel.fromJson(await _client.postJson(
        '/journeys',
        authenticated: true,
        body: {'service_id': serviceId, 'language': language},
      ));

  Future<SavedJourneyModel> updateJourneyProgress({
    required String journeyId,
    required int expectedVersion,
    required Iterable<int> completedStepNumbers,
    required Iterable<String> checkedDocumentIds,
  }) async =>
      SavedJourneyModel.fromJson(await _client.patchJson(
        '/journeys/$journeyId/progress',
        authenticated: true,
        body: {
          'expected_version': expectedVersion,
          'completed_step_numbers': completedStepNumbers.toList()..sort(),
          'checked_document_ids': checkedDocumentIds.toList()..sort(),
        },
      ));
}

String _string(Object? value) => value is String ? value : '';

final applicationRepositoryProvider = Provider<ApplicationRepository>((ref) {
  return ApplicationRepository(ref.watch(apiClientProvider));
});

final formTemplatesProvider =
    FutureProvider.family<List<FormTemplateModel>, String>(
  (ref, serviceId) =>
      ref.watch(applicationRepositoryProvider).listTemplates(serviceId),
);
final applicationDraftsProvider = FutureProvider<List<ApplicationDraftModel>>(
  (ref) => ref.watch(applicationRepositoryProvider).listDrafts(),
);
final applicationDraftProvider =
    FutureProvider.family<ApplicationDraftModel, String>(
  (ref, id) => ref.watch(applicationRepositoryProvider).getDraft(id),
);
final documentChecklistProvider =
    FutureProvider.family<DocumentChecklistModel, String>(
  (ref, id) => ref.watch(applicationRepositoryProvider).getChecklist(id),
);
final applicationReviewProvider =
    FutureProvider.family<ApplicationReviewModel, String>(
  (ref, id) => ref.watch(applicationRepositoryProvider).getReview(id),
);
final trackingProvider = FutureProvider<List<TrackingItemModel>>(
  (ref) => ref.watch(applicationRepositoryProvider).listSubmissions(),
);
final receiptProvider = FutureProvider.family<TrackingItemModel, String>(
  (ref, draftId) =>
      ref.watch(applicationRepositoryProvider).getSubmission(draftId),
);
final walletProvider = FutureProvider.family<WalletModel, String>(
  (ref, language) =>
      ref.watch(applicationRepositoryProvider).getWallet(language),
);
final notificationsProvider =
    FutureProvider.family<NotificationListModel, String>(
  (ref, language) =>
      ref.watch(applicationRepositoryProvider).listNotifications(language),
);
final notificationPreferencesProvider =
    FutureProvider<NotificationPreferencesModel>(
  (ref) =>
      ref.watch(applicationRepositoryProvider).getNotificationPreferences(),
);
final savedJourneysProvider = FutureProvider<List<SavedJourneyModel>>(
  (ref) => ref.watch(applicationRepositoryProvider).listSavedJourneys(),
);

@immutable
class PendingDraftSync {
  const PendingDraftSync({
    required this.draftId,
    required this.expectedVersion,
    required this.answers,
    required this.status,
    required this.attempts,
    required this.nextAttemptAt,
    required this.conflicted,
  });
  factory PendingDraftSync.fromJson(Map<String, dynamic> json) =>
      PendingDraftSync(
        draftId: _string(json['draft_id']),
        expectedVersion: (json['expected_version'] as num).toInt(),
        answers: Map<String, dynamic>.from(json['answers'] as Map),
        status: json['status'] as String?,
        attempts: (json['attempts'] as num?)?.toInt() ?? 0,
        nextAttemptAt:
            DateTime.tryParse(json['next_attempt_at'] as String? ?? ''),
        conflicted: json['conflicted'] == true,
      );
  final String draftId;
  final int expectedVersion;
  final Map<String, dynamic> answers;
  final String? status;
  final int attempts;
  final DateTime? nextAttemptAt;
  final bool conflicted;
  Map<String, dynamic> toJson() => {
        'draft_id': draftId,
        'expected_version': expectedVersion,
        'answers': answers,
        if (status != null) 'status': status,
        'attempts': attempts,
        if (nextAttemptAt != null)
          'next_attempt_at': nextAttemptAt!.toUtc().toIso8601String(),
        'conflicted': conflicted,
      };
}

class EncryptedDraftSyncStore {
  EncryptedDraftSyncStore(this._storage);
  final FlutterSecureStorage _storage;
  String _key(String uid) => 'govsavi.draft-sync.v1.$uid';

  Future<List<PendingDraftSync>> read(String uid) async {
    final raw = await _storage.read(key: _key(uid));
    if (raw == null || raw.isEmpty) return const [];
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! List) return const [];
      return decoded
          .whereType<Map<Object?, Object?>>()
          .map((item) =>
              PendingDraftSync.fromJson(Map<String, dynamic>.from(item)))
          .toList(growable: true);
    } on FormatException {
      return const [];
    } on TypeError {
      return const [];
    }
  }

  Future<void> write(String uid, List<PendingDraftSync> items) async {
    if (items.isEmpty) {
      await _storage.delete(key: _key(uid));
      return;
    }
    await _storage.write(
      key: _key(uid),
      value: jsonEncode(items.map((item) => item.toJson()).toList()),
    );
  }
}

class DraftSyncCoordinator {
  DraftSyncCoordinator(this._repository, this._store, {this.onSynced});
  final ApplicationRepository _repository;
  final EncryptedDraftSyncStore _store;
  final void Function(String draftId)? onSynced;
  bool _running = false;
  final Map<String, Timer> _timers = {};

  Future<List<PendingDraftSync>> pending(String uid) => _store.read(uid);

  Future<void> enqueue(String uid, PendingDraftSync item) async {
    final items = await _store.read(uid);
    items.removeWhere((existing) => existing.draftId == item.draftId);
    if (items.length >= 20) {
      throw const AppException(
        code: ApiErrorCode.serviceUnavailable,
        message: 'Offline draft queue is full.',
        statusCode: 503,
      );
    }
    await _store.write(uid, [...items, item]);
    onSynced?.call(item.draftId);
  }

  Future<void> discardConflict(String uid, String draftId) async {
    final items = await _store.read(uid)
      ..removeWhere((item) => item.draftId == draftId);
    await _store.write(uid, items);
  }

  Future<void> syncPending(String uid) async {
    if (_running) return;
    _running = true;
    try {
      final items = await _store.read(uid);
      final nextRetry = items
          .where((item) =>
              !item.conflicted &&
              item.attempts < 5 &&
              item.nextAttemptAt != null &&
              item.nextAttemptAt!.isAfter(DateTime.now()))
          .map((item) => item.nextAttemptAt!)
          .fold<DateTime?>(
              null,
              (earliest, candidate) =>
                  earliest == null || candidate.isBefore(earliest)
                      ? candidate
                      : earliest);
      if (nextRetry != null) {
        _schedule(uid, nextRetry.difference(DateTime.now()));
      }
      for (var index = 0; index < items.length; index++) {
        final item = items[index];
        if (item.conflicted || item.attempts >= 5) continue;
        if (item.nextAttemptAt?.isAfter(DateTime.now()) ?? false) continue;
        try {
          await _repository.syncDraft(
            draftId: item.draftId,
            expectedVersion: item.expectedVersion,
            answers: item.answers,
            status: item.status,
          );
          onSynced?.call(item.draftId);
          items.removeAt(index--);
        } on AppException catch (error) {
          if (error.isConflict) {
            items[index] = PendingDraftSync(
              draftId: item.draftId,
              expectedVersion: item.expectedVersion,
              answers: item.answers,
              status: item.status,
              attempts: item.attempts,
              nextAttemptAt: null,
              conflicted: true,
            );
            continue;
          }
          final attempts = item.attempts + 1;
          final delay = Duration(seconds: min(60, 1 << attempts));
          items[index] = PendingDraftSync(
            draftId: item.draftId,
            expectedVersion: item.expectedVersion,
            answers: item.answers,
            status: item.status,
            attempts: attempts,
            nextAttemptAt: DateTime.now().add(delay),
            conflicted: false,
          );
          if (attempts < 5) _schedule(uid, delay);
        } catch (_) {
          final attempts = item.attempts + 1;
          final delay = Duration(seconds: min(60, 1 << attempts));
          items[index] = PendingDraftSync(
            draftId: item.draftId,
            expectedVersion: item.expectedVersion,
            answers: item.answers,
            status: item.status,
            attempts: attempts,
            nextAttemptAt: DateTime.now().add(delay),
            conflicted: false,
          );
          if (attempts < 5) _schedule(uid, delay);
        }
      }
      await _store.write(uid, items);
    } finally {
      _running = false;
    }
  }

  void _schedule(String uid, Duration delay) {
    _timers[uid]?.cancel();
    _timers[uid] = Timer(delay, () => unawaited(syncPending(uid)));
  }

  void dispose() {
    for (final timer in _timers.values) {
      timer.cancel();
    }
  }
}

final encryptedDraftSyncStoreProvider = Provider<EncryptedDraftSyncStore>(
    (ref) => EncryptedDraftSyncStore(const FlutterSecureStorage()));

final pendingDraftSyncProvider =
    FutureProvider.family<List<PendingDraftSync>, String>(
  (ref, uid) => ref.watch(encryptedDraftSyncStoreProvider).read(uid),
);

final draftSyncCoordinatorProvider = Provider<DraftSyncCoordinator>((ref) {
  final coordinator = DraftSyncCoordinator(
    ApplicationRepository(ref.watch(apiClientProvider)),
    ref.watch(encryptedDraftSyncStoreProvider),
    onSynced: (draftId) {
      ref.invalidate(applicationDraftProvider(draftId));
      ref.invalidate(applicationDraftsProvider);
      final uid = ref.read(authRepositoryProvider).currentUser?.uid;
      if (uid != null) ref.invalidate(pendingDraftSyncProvider(uid));
    },
  );
  ref.onDispose(coordinator.dispose);
  final initialUid = ref.watch(authRepositoryProvider).currentUser?.uid;
  if (initialUid != null) unawaited(coordinator.syncPending(initialUid));
  ref.listen(connectivityStatusProvider, (previous, next) {
    final uid = ref.read(authRepositoryProvider).currentUser?.uid;
    if (uid != null && next.asData?.value == true) {
      unawaited(coordinator.syncPending(uid));
    }
  });
  ref.listen(authStateProvider, (previous, next) {
    final uid = next.asData?.value?.uid;
    if (uid != null) unawaited(coordinator.syncPending(uid));
  });
  return coordinator;
});

String createSubmissionIdempotencyKey({Random? random}) {
  final source = random ?? Random.secure();
  const alphabet =
      'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._~-';
  return List.generate(32, (_) => alphabet[source.nextInt(alphabet.length)])
      .join();
}
