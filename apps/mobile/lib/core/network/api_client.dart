import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:govsavi_mobile/app/config/app_config.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:http/http.dart' as http;

/// Response from `GET /api/v1/health`.
class HealthStatus {
  const HealthStatus({
    required this.status,
    required this.service,
    required this.version,
  });

  factory HealthStatus.fromJson(Map<String, dynamic> json) {
    return HealthStatus(
      status: json['status'] as String? ?? 'unknown',
      service: json['service'] as String? ?? 'GovSavi',
      version: json['version'] as String? ?? '0.0.0',
    );
  }

  final String status;
  final String service;
  final String version;

  bool get isHealthy => status == 'ok';
}

typedef TokenReader = Future<String?> Function();

/// Versioned REST API client aligned with GovSavi FastAPI `/api/v1` error contracts.
class GovSaviApiClient {
  GovSaviApiClient({
    required this.config,
    http.Client? httpClient,
    TokenReader? readToken,
  })  : _client = httpClient ?? http.Client(),
        _readToken = readToken;

  final AppConfig config;
  final http.Client _client;
  final TokenReader? _readToken;

  Uri _buildUri(String path, [Map<String, String>? queryParameters]) {
    final normalizedPath = path.startsWith('/') ? path : '/$path';
    final uri = Uri.parse('${config.apiBaseUrl}$normalizedPath');
    if (queryParameters == null || queryParameters.isEmpty) {
      return uri;
    }
    return uri.replace(queryParameters: queryParameters);
  }

  Future<Map<String, String>> _headers({bool authenticated = false}) async {
    final headers = <String, String>{
      'Accept': 'application/json',
      'Content-Type': 'application/json',
    };
    if (authenticated && _readToken != null) {
      final token = await _readToken();
      if (token != null && token.isNotEmpty) {
        headers['Authorization'] = 'Bearer $token';
      }
    }
    return headers;
  }

  Future<Map<String, dynamic>> getJson(
    String path, {
    Map<String, String>? queryParameters,
    bool authenticated = false,
  }) async {
    final uri = _buildUri(path, queryParameters);
    try {
      final response = await _client
          .get(uri, headers: await _headers(authenticated: authenticated))
          .timeout(AppConstants.apiTimeout);
      return _decodeObjectResponse(response);
    } on AppException {
      rethrow;
    } on TimeoutException {
      throw const AppException(
        code: ApiErrorCode.networkError,
        message: 'Request timed out while contacting GovSavi.',
      );
    } on SocketException {
      throw const AppException(
        code: ApiErrorCode.networkError,
        message: 'Network unavailable while contacting GovSavi.',
      );
    } catch (_) {
      throw const AppException(
        code: ApiErrorCode.networkError,
        message: 'Unexpected connection error.',
      );
    }
  }

  Future<Map<String, dynamic>> postJson(
    String path, {
    required Map<String, dynamic> body,
    bool authenticated = false,
  }) async {
    final uri = _buildUri(path);
    try {
      final response = await _client
          .post(
            uri,
            headers: await _headers(authenticated: authenticated),
            body: jsonEncode(body),
          )
          .timeout(AppConstants.apiTimeout);
      return _decodeObjectResponse(response);
    } on AppException {
      rethrow;
    } on TimeoutException {
      throw const AppException(
        code: ApiErrorCode.networkError,
        message: 'Request timed out while contacting GovSavi.',
      );
    } on SocketException {
      throw const AppException(
        code: ApiErrorCode.networkError,
        message: 'Network unavailable while contacting GovSavi.',
      );
    } catch (_) {
      throw const AppException(
        code: ApiErrorCode.networkError,
        message: 'Unexpected connection error.',
      );
    }
  }

  Future<Map<String, dynamic>> patchJson(
    String path, {
    required Map<String, dynamic> body,
    bool authenticated = false,
  }) async {
    final uri = _buildUri(path);
    try {
      final response = await _client
          .patch(
            uri,
            headers: await _headers(authenticated: authenticated),
            body: jsonEncode(body),
          )
          .timeout(AppConstants.apiTimeout);
      return _decodeObjectResponse(response);
    } on AppException {
      rethrow;
    } on TimeoutException {
      throw const AppException(
        code: ApiErrorCode.networkError,
        message: 'Request timed out while contacting GovSavi.',
      );
    } on SocketException {
      throw const AppException(
        code: ApiErrorCode.networkError,
        message: 'Network unavailable while contacting GovSavi.',
      );
    } catch (_) {
      throw const AppException(
        code: ApiErrorCode.networkError,
        message: 'Unexpected connection error.',
      );
    }
  }

  Map<String, dynamic> _decodeObjectResponse(http.Response response) {
    final requestId = response.headers['x-request-id'];
    final decoded = _tryDecodeJson(response.body);

    if (response.statusCode >= 200 && response.statusCode < 300) {
      if (response.statusCode == 204) {
        return <String, dynamic>{};
      }
      if (decoded is Map<String, dynamic>) {
        return decoded;
      }
      throw const AppException(
        code: ApiErrorCode.httpError,
        message: 'The server returned an invalid response.',
      );
    }

    final errorValue =
        decoded is Map<String, dynamic> ? decoded['error'] : null;
    if (errorValue is Map) {
      final errorMap = Map<String, dynamic>.fromEntries(
        errorValue.entries
            .where((entry) => entry.key is String)
            .map((entry) => MapEntry(entry.key as String, entry.value)),
      );
      final rawDetails = errorMap['details'];
      final details = <ApiErrorDetail>[
        if (rawDetails is List)
          for (final entry in rawDetails)
            if (entry is Map)
              ApiErrorDetail.fromJson(
                Map<String, dynamic>.fromEntries(
                  entry.entries
                      .where((item) => item.key is String)
                      .map((item) => MapEntry(item.key as String, item.value)),
                ),
              ),
      ];
      final rawCode = errorMap['code'];
      final rawMessage = errorMap['message'];
      final rawRequestId =
          decoded is Map<String, dynamic> ? decoded['request_id'] : null;
      throw AppException(
        code: ApiErrorCode.fromWire(rawCode is String ? rawCode : null),
        message: rawMessage is String ? rawMessage : 'Request failed.',
        statusCode: response.statusCode,
        requestId: rawRequestId is String ? rawRequestId : requestId,
        details: details,
      );
    }

    throw AppException(
      code: response.statusCode == 404
          ? ApiErrorCode.resourceNotFound
          : ApiErrorCode.httpError,
      message: 'Request failed with status ${response.statusCode}.',
      statusCode: response.statusCode,
      requestId: requestId,
    );
  }

  dynamic _tryDecodeJson(String rawBody) {
    if (rawBody.trim().isEmpty) {
      return null;
    }
    try {
      return jsonDecode(rawBody);
    } catch (_) {
      return null;
    }
  }

  Future<HealthStatus> getHealth() async {
    final json = await getJson('/health');
    return HealthStatus.fromJson(json);
  }
}
