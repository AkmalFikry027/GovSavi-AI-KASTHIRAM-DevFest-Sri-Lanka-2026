import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/services/catalog_models.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';

class CatalogRepository {
  const CatalogRepository(this._client);

  final GovSaviApiClient _client;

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
    final json = await _client.getJson('/services', queryParameters: query);
    return ServiceListPage.fromJson(json);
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
    final json =
        await _client.getJson('/services/search', queryParameters: params);
    return ServiceListPage.fromJson(json);
  }

  Future<ServiceDetail> getServiceDetail({
    required String serviceId,
    String lang = 'en',
  }) async {
    final json = await _client.getJson(
      '/services/$serviceId',
      queryParameters: {'lang': lang},
    );
    final detail = ServiceDetail.fromJson(json);
    if (detail.serviceId != serviceId) {
      throw const AppException(
        code: ApiErrorCode.httpError,
        message: 'The server returned an invalid service detail.',
      );
    }
    return detail;
  }

  Future<List<Department>> listDepartments({
    String lang = 'en',
    int limit = 20,
    int offset = 0,
  }) async {
    final json = await _client.getJson(
      '/departments',
      queryParameters: {
        'lang': lang,
        'limit': '$limit',
        'offset': '$offset',
      },
    );
    final rawItems = json['items'] as List<dynamic>? ?? const [];
    return rawItems
        .whereType<Map<String, dynamic>>()
        .map(Department.fromJson)
        .toList(growable: false);
  }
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
