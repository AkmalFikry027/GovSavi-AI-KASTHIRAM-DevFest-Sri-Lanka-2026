import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/services/catalog_models.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

class CatalogRepository {
  CatalogRepository(
    this._client, {
    Future<SharedPreferences> Function()? loadPreferences,
    DateTime Function()? clock,
  })  : _loadPreferences = loadPreferences ?? SharedPreferences.getInstance,
        _clock = clock ?? DateTime.now;

  final GovSaviApiClient _client;
  final Future<SharedPreferences> Function() _loadPreferences;
  final DateTime Function() _clock;

  Future<ServiceListPage> listServices({
    String lang = 'en',
    String? category,
    String? departmentId,
    int limit = 20,
    int offset = 0,
  }) async {
    final query = <String, String>{
      'lang': lang,
      'limit': '$limit',
      'offset': '$offset',
      if (category != null && category.isNotEmpty) 'category': category,
      if (departmentId != null && departmentId.isNotEmpty)
        'department_id': departmentId,
    };
    final key = _listCacheKey(lang, category, departmentId, limit, offset);
    try {
      final json = await _client.getJson('/services', queryParameters: query);
      await _writeCache(key, json);
      return ServiceListPage.fromJson(json);
    } on AppException catch (error) {
      if (!error.isOfflineOrUnavailable) rethrow;
      final cached = await _readCache(key);
      if (cached == null) rethrow;
      return ServiceListPage.fromJson(cached.payload).copyWith(
        isOfflineCopy: true,
        cachedAt: cached.cachedAt,
      );
    }
  }

  Future<ServiceListPage> searchServices({
    required String query,
    String lang = 'en',
    String? category,
    String? departmentId,
    int limit = 20,
    int offset = 0,
  }) async {
    final params = <String, String>{
      'q': query,
      'lang': lang,
      'limit': '$limit',
      'offset': '$offset',
      if (category != null && category.isNotEmpty) 'category': category,
      if (departmentId != null && departmentId.isNotEmpty)
        'department_id': departmentId,
    };
    try {
      final json =
          await _client.getJson('/services/search', queryParameters: params);
      return ServiceListPage.fromJson(json);
    } on AppException catch (error) {
      if (!error.isOfflineOrUnavailable) rethrow;
      final cached = await _readCache(
        _listCacheKey(lang, category, departmentId, limit, offset),
      );
      final fallback = cached ??
          await _readCache(_listCacheKey(lang, null, null, limit, offset));
      if (fallback == null) rethrow;
      final queryText = query.trim().toLowerCase();
      final matches = ServiceListPage.fromJson(fallback.payload).items.where(
        (item) {
          final matchesCategory = category == null || item.category == category;
          final matchesDepartment =
              departmentId == null || item.departmentId == departmentId;
          final searchable =
              '${item.title} ${item.description} ${item.departmentName}'
                  .toLowerCase();
          return matchesCategory &&
              matchesDepartment &&
              searchable.contains(queryText);
        },
      ).toList(growable: false);
      return ServiceListPage.fromJson(fallback.payload).copyWith(
        items: matches,
        total: matches.length,
        isOfflineCopy: true,
        cachedAt: fallback.cachedAt,
      );
    }
  }

  Future<ServiceDetail> getServiceDetail({
    required String serviceId,
    String lang = 'en',
  }) async {
    final key = 'govsavi.public_catalog.detail.v1.$lang.$serviceId';
    try {
      final json = await _client.getJson(
        '/services/$serviceId',
        queryParameters: {'lang': lang},
      );
      await _writeCache(key, json);
      return _parseDetail(json, serviceId);
    } on AppException catch (error) {
      if (!error.isOfflineOrUnavailable) rethrow;
      final cached = await _readCache(key);
      if (cached == null) rethrow;
      return _parseDetail(cached.payload, serviceId).copyWith(
        isOfflineCopy: true,
        cachedAt: cached.cachedAt,
      );
    }
  }

  Future<List<Department>> listDepartments({
    String lang = 'en',
    int limit = 20,
    int offset = 0,
  }) async {
    final key = 'govsavi.public_catalog.departments.v1.$lang.$limit.$offset';
    Map<String, dynamic> json;
    DateTime? cachedAt;
    try {
      json = await _client.getJson(
        '/departments',
        queryParameters: {
          'lang': lang,
          'limit': '$limit',
          'offset': '$offset',
        },
      );
      await _writeCache(key, json);
    } on AppException catch (error) {
      if (!error.isOfflineOrUnavailable) rethrow;
      final cached = await _readCache(key);
      if (cached == null) rethrow;
      json = cached.payload;
      cachedAt = cached.cachedAt;
    }
    final rawItems = json['items'] as List<dynamic>? ?? const [];
    return rawItems
        .whereType<Map<String, dynamic>>()
        .map(Department.fromJson)
        .map((department) => cachedAt == null
            ? department
            : department.copyWith(isOfflineCopy: true, cachedAt: cachedAt))
        .toList(growable: false);
  }

  ServiceDetail _parseDetail(Map<String, dynamic> json, String serviceId) {
    final detail = ServiceDetail.fromJson(json);
    if (detail.serviceId != serviceId) {
      throw const AppException(
        code: ApiErrorCode.httpError,
        message: 'The server returned an invalid service detail.',
      );
    }
    return detail;
  }

  String _listCacheKey(
    String language,
    String? category,
    String? departmentId,
    int limit,
    int offset,
  ) =>
      'govsavi.public_catalog.services.v1.$language.'
      '${category ?? 'all'}.${departmentId ?? 'all'}.$limit.$offset';

  Future<void> _writeCache(String key, Map<String, dynamic> payload) async {
    final preferences = await _loadPreferences();
    final value = jsonEncode({
      'cached_at': _clock().toUtc().toIso8601String(),
      'payload': payload,
    });
    final saved = await preferences.setString(key, value);
    if (!saved) throw StateError('Could not save the public service cache.');
  }

  Future<_CachedResponse?> _readCache(String key) async {
    final preferences = await _loadPreferences();
    final raw = preferences.getString(key);
    if (raw == null) return null;
    final decoded = jsonDecode(raw);
    if (decoded is! Map<Object?, Object?>) {
      throw const FormatException('Stored service catalogue data is invalid.');
    }
    final rawPayload = decoded['payload'];
    final rawCachedAt = decoded['cached_at'];
    if (rawPayload is! Map<Object?, Object?> || rawCachedAt is! String) {
      throw const FormatException('Stored service catalogue data is invalid.');
    }
    final cachedAt = DateTime.tryParse(rawCachedAt);
    if (cachedAt == null) {
      throw const FormatException('Stored catalogue date is invalid.');
    }
    return _CachedResponse(
      payload: Map<String, dynamic>.fromEntries(
        rawPayload.entries
            .where((entry) => entry.key is String)
            .map((entry) => MapEntry(entry.key as String, entry.value)),
      ),
      cachedAt: cachedAt.toLocal(),
    );
  }
}

class _CachedResponse {
  const _CachedResponse({required this.payload, required this.cachedAt});

  final Map<String, dynamic> payload;
  final DateTime cachedAt;
}

final catalogRepositoryProvider = Provider<CatalogRepository>((ref) {
  return CatalogRepository(ref.watch(apiClientProvider));
});

@immutable
class ServiceQueryFilter {
  const ServiceQueryFilter({
    this.query = '',
    this.category,
    this.departmentId,
  });

  final String query;
  final String? category;
  final String? departmentId;

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is ServiceQueryFilter &&
          other.query == query &&
          other.category == category &&
          other.departmentId == departmentId;

  @override
  int get hashCode => Object.hash(query, category, departmentId);
}

final servicesCatalogProvider =
    FutureProvider.family<ServiceListPage, ServiceQueryFilter>((ref, filter) {
  final repo = ref.watch(catalogRepositoryProvider);
  final lang = ref.watch(accessibilitySettingsProvider).language.code;
  final trimmed = filter.query.trim();
  if (trimmed.isNotEmpty) {
    return repo.searchServices(
      query: trimmed,
      lang: lang,
      category: filter.category,
      departmentId: filter.departmentId,
    );
  }
  return repo.listServices(
    lang: lang,
    category: filter.category,
    departmentId: filter.departmentId,
  );
});

final serviceDetailProvider =
    FutureProvider.family<ServiceDetail, String>((ref, serviceId) {
  final repo = ref.watch(catalogRepositoryProvider);
  final lang = ref.watch(accessibilitySettingsProvider).language.code;
  return repo.getServiceDetail(serviceId: serviceId, lang: lang);
});

final departmentsListProvider = FutureProvider<List<Department>>((ref) {
  final repo = ref.watch(catalogRepositoryProvider);
  final lang = ref.watch(accessibilitySettingsProvider).language.code;
  return repo.listDepartments(lang: lang);
});
