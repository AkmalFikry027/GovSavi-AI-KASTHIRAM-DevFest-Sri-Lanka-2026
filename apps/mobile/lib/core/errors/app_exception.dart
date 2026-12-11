import 'package:flutter/foundation.dart';

/// Structured error codes aligned with `backend/app/core/exceptions/codes.py`.
enum ApiErrorCode {
  invalidRequest('INVALID_REQUEST'),
  authenticationRequired('AUTHENTICATION_REQUIRED'),
  permissionDenied('PERMISSION_DENIED'),
  resourceNotFound('RESOURCE_NOT_FOUND'),
  methodNotAllowed('METHOD_NOT_ALLOWED'),
  resourceConflict('RESOURCE_CONFLICT'),
  payloadTooLarge('PAYLOAD_TOO_LARGE'),
  rateLimitExceeded('RATE_LIMIT_EXCEEDED'),
  serviceUnavailable('SERVICE_UNAVAILABLE'),
  safetyPolicyDenied('SAFETY_POLICY_DENIED'),
  httpError('HTTP_ERROR'),
  internalError('INTERNAL_ERROR'),
  networkError('NETWORK_ERROR'),
  unknown('UNKNOWN');

  const ApiErrorCode(this.wireValue);
  final String wireValue;

  static ApiErrorCode fromWire(String? value) {
    for (final code in ApiErrorCode.values) {
      if (code.wireValue == value) {
        return code;
      }
    }
    return ApiErrorCode.unknown;
  }
}

@immutable
class ApiErrorDetail {
  const ApiErrorDetail({this.location, this.code});

  factory ApiErrorDetail.fromJson(Map<String, dynamic> json) {
    final rawLocation = json['location'];
    final location = switch (rawLocation) {
      String value => value,
      List<dynamic> values => values
          .where((value) => value is String || value is int)
          .map((value) => value.toString())
          .join('.'),
      _ => null,
    };
    final rawCode = json['code'];
    return ApiErrorDetail(
      location: location == null || location.isEmpty ? null : location,
      code: rawCode is String ? rawCode : null,
    );
  }

  final String? location;
  final String? code;
}

@immutable
class AppException implements Exception {
  const AppException({
    required this.code,
    required this.message,
    this.statusCode,
    this.requestId,
    this.retryAfter,
    this.details = const <ApiErrorDetail>[],
  });

  final ApiErrorCode code;
  final String message;
  final int? statusCode;
  final String? requestId;
  final Duration? retryAfter;
  final List<ApiErrorDetail> details;

  bool get isUnauthorized =>
      statusCode == 401 || code == ApiErrorCode.authenticationRequired;

  bool get isNotFound =>
      statusCode == 404 || code == ApiErrorCode.resourceNotFound;

  bool get isConflict =>
      statusCode == 409 || code == ApiErrorCode.resourceConflict;

  bool get isRateLimited =>
      statusCode == 429 || code == ApiErrorCode.rateLimitExceeded;

  bool get isOfflineOrUnavailable =>
      code == ApiErrorCode.networkError ||
      code == ApiErrorCode.serviceUnavailable ||
      statusCode == 503;

  @override
  String toString() =>
      'AppException(code: ${code.wireValue}, status: $statusCode, requestId: $requestId)';
}
