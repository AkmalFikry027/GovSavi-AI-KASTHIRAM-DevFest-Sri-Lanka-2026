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
typedef UnauthorizedHandler = Future<void> Function();

class ApiRequestCancellation {
  final Completer<void> _cancelled = Completer<void>();

  bool get isCancelled => _cancelled.isCompleted;
  Future<void> get whenCancelled => _cancelled.future;

  void cancel() {
    if (!_cancelled.isCompleted) {
      _cancelled.complete();
    }
  }
}

class ApiRequestCancelled implements Exception {
  const ApiRequestCancelled();
}

/// Versioned REST API client aligned with GovSavi FastAPI `/api/v1` error contracts.
class GovSaviApiClient {
  GovSaviApiClient({
    required this.config,
    http.Client? httpClient,
    TokenReader? readToken,
    UnauthorizedHandler? onUnauthorized,
  })  : _client = httpClient ?? http.Client(),
        _readToken = readToken,
        _onUnauthorized = onUnauthorized;

  final AppConfig config;
  final http.Client _client;
  final TokenReader? _readToken;
  final UnauthorizedHandler? _onUnauthorized;

  void close() => _client.close();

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
    ApiRequestCancellation? cancellation,
  }) async {
    return _sendJson(
      'GET',
      path,
      queryParameters: queryParameters,
      authenticated: authenticated,
      cancellation: cancellation,
    );
  }

  /// Reads a JSON array of objects without weakening object-response parsing.
  Future<List<Map<String, dynamic>>> getListJson(
    String path, {
    Map<String, String>? queryParameters,
    bool authenticated = false,
    ApiRequestCancellation? cancellation,
  }) async {
    final value = await _sendJsonValue(
      'GET',
      path,
      queryParameters: queryParameters,
      authenticated: authenticated,
      cancellation: cancellation,
    );
    if (value is List && value.every((item) => item is Map<String, dynamic>)) {
      return value.cast<Map<String, dynamic>>();
    }
    throw const AppException(
      code: ApiErrorCode.httpError,
      message: 'The server returned an invalid list response.',
    );
  }

  Future<Map<String, dynamic>> postJson(
    String path, {
    required Map<String, dynamic> body,
    bool authenticated = false,
    ApiRequestCancellation? cancellation,
  }) async {
    return _sendJson(
      'POST',
      path,
      body: body,
      authenticated: authenticated,
      cancellation: cancellation,
    );
  }

  Future<Map<String, dynamic>> postEmptyJson(
    String path, {
    bool authenticated = false,
    ApiRequestCancellation? cancellation,
  }) =>
      _sendJson(
        'POST',
        path,
        authenticated: authenticated,
        cancellation: cancellation,
      );

  Future<Map<String, dynamic>> patchJson(
    String path, {
    required Map<String, dynamic> body,
    bool authenticated = false,
    ApiRequestCancellation? cancellation,
  }) async {
    return _sendJson(
      'PATCH',
      path,
      body: body,
      authenticated: authenticated,
      cancellation: cancellation,
    );
  }

  Future<Map<String, dynamic>> deleteJson(
    String path, {
    Map<String, dynamic>? body,
    Map<String, String>? queryParameters,
    bool authenticated = false,
    ApiRequestCancellation? cancellation,
  }) {
    return _sendJson(
      'DELETE',
      path,
      body: body,
      queryParameters: queryParameters,
      authenticated: authenticated,
      cancellation: cancellation,
    );
  }

  Future<Map<String, dynamic>> _sendJson(
    String method,
    String path, {
    Map<String, String>? queryParameters,
    Map<String, dynamic>? body,
    bool authenticated = false,
    ApiRequestCancellation? cancellation,
  }) async {
    final value = await _sendJsonValue(
      method,
      path,
      queryParameters: queryParameters,
      body: body,
      authenticated: authenticated,
      cancellation: cancellation,
    );
    if (value is Map<String, dynamic>) {
      return value;
    }
    throw const AppException(
      code: ApiErrorCode.httpError,
      message: 'The server returned an invalid response.',
    );
  }

  Future<dynamic> _sendJsonValue(
    String method,
    String path, {
    Map<String, String>? queryParameters,
    Map<String, dynamic>? body,
    bool authenticated = false,
    ApiRequestCancellation? cancellation,
  }) async {
    try {
      final request = http.AbortableRequest(
        method,
        _buildUri(path, queryParameters),
        abortTrigger: cancellation?.whenCancelled,
      );
      request.headers.addAll(await _headers(authenticated: authenticated));
      if (body != null) {
        request.body = jsonEncode(body);
      }

      final streamed = await _client.send(request).timeout(
            AppConstants.apiTimeout,
          );
      final response = await http.Response.fromStream(streamed).timeout(
        AppConstants.apiTimeout,
      );
      return _decodeJsonResponse(response);
    } on AppException catch (error) {
      if (error.isUnauthorized && authenticated) {
        await _onUnauthorized?.call();
      }
      rethrow;
    } on http.RequestAbortedException {
      if (cancellation?.isCancelled ?? false) {
        throw const ApiRequestCancelled();
      }
      throw const AppException(
        code: ApiErrorCode.networkError,
        message: 'The request could not be completed.',
      );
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
    } on http.ClientException {
      throw const AppException(
        code: ApiErrorCode.networkError,
        message: 'Network unavailable while contacting GovSavi.',
      );
    }
  }

  dynamic _decodeJsonResponse(http.Response response) {
    final requestId = response.headers['x-request-id'];
    final decoded = _tryDecodeJson(response.body);

    if (response.statusCode >= 200 && response.statusCode < 300) {
      if (response.statusCode == 204) {
        return <String, dynamic>{};
      }
      if (decoded is Map<String, dynamic> || decoded is List) {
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
        retryAfter: _parseRetryAfter(response.headers['retry-after']),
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
    } on FormatException {
      return null;
    }
  }

  Duration? _parseRetryAfter(String? value) {
    if (value == null) {
      return null;
    }
    final seconds = int.tryParse(value);
    if (seconds != null) {
      return Duration(seconds: seconds < 0 ? 0 : seconds);
    }
    try {
      final wait = HttpDate.parse(value).difference(DateTime.now().toUtc());
      return wait.isNegative ? Duration.zero : wait;
    } on FormatException {
      return null;
    }
  }

  Future<HealthStatus> getHealth() async {
    final json = await getJson('/health');
    return HealthStatus.fromJson(json);
  }
}
