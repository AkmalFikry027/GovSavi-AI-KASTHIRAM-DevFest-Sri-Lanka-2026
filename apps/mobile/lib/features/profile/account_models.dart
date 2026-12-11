import 'package:flutter/foundation.dart';

@immutable
class CitizenProfileModel {
  const CitizenProfileModel({
    this.preferredDisplayName,
    required this.preferredLanguage,
    required this.accessibilityPreferences,
    required this.createdAt,
    required this.updatedAt,
    required this.version,
  });

  factory CitizenProfileModel.fromJson(Map<String, dynamic> json) {
    final prefs =
        (json['accessibility_preferences'] as Map<String, dynamic>?) ??
            const <String, dynamic>{};
    return CitizenProfileModel(
      preferredDisplayName: json['preferred_display_name'] as String?,
      preferredLanguage: json['preferred_language'] as String? ?? 'en',
      accessibilityPreferences: Map<String, bool>.fromEntries(
        prefs.entries.map((e) => MapEntry(e.key, e.value == true)),
      ),
      createdAt: json['created_at'] as String? ?? '',
      updatedAt: json['updated_at'] as String? ?? '',
      version: (json['version'] as num?)?.toInt() ?? 1,
    );
  }

  final String? preferredDisplayName;
  final String preferredLanguage;
  final Map<String, bool> accessibilityPreferences;
  final String createdAt;
  final String updatedAt;
  final int version;
}

@immutable
class CitizenAccountModel {
  const CitizenAccountModel({
    required this.citizenId,
    required this.accountStatus,
    this.profile,
    this.deletionRequestId,
    this.deletionRequestedAt,
  });

  factory CitizenAccountModel.fromJson(Map<String, dynamic> json) {
    final rawProfile = json['profile'];
    return CitizenAccountModel(
      citizenId: json['citizen_id'] as String? ?? '',
      accountStatus: json['account_status'] as String? ?? 'unknown',
      profile: rawProfile is Map<String, dynamic>
          ? CitizenProfileModel.fromJson(rawProfile)
          : null,
      deletionRequestId: json['deletion_request_id'] as String?,
      deletionRequestedAt: json['deletion_requested_at'] as String?,
    );
  }

  final String citizenId;
  final String accountStatus;
  final CitizenProfileModel? profile;
  final String? deletionRequestId;
  final String? deletionRequestedAt;
}

@immutable
class IdentityAssuranceModel {
  const IdentityAssuranceModel({
    required this.state,
    required this.evidenceClass,
    required this.assuranceLevel,
    required this.currentlyEffective,
    this.providerCode,
    this.issuedAt,
    this.expiresAt,
    this.revokedAt,
    this.simulationNotice,
  });

  factory IdentityAssuranceModel.fromJson(Map<String, dynamic> json) {
    final simMeta = json['simulation_metadata'];
    String? notice;
    if (simMeta is Map<String, dynamic>) {
      notice = (simMeta['disclaimer'] ?? simMeta['notice'] ?? simMeta['label'])
          as String?;
    }
    return IdentityAssuranceModel(
      state: json['state'] as String? ?? 'unverified',
      evidenceClass: json['evidence_class'] as String? ?? 'none',
      assuranceLevel: (json['assurance_level'] as num?)?.toInt() ?? 0,
      currentlyEffective: json['currently_effective'] as bool? ?? false,
      providerCode: json['provider_code'] as String?,
      issuedAt: json['issued_at'] as String?,
      expiresAt: json['expires_at'] as String?,
      revokedAt: json['revoked_at'] as String?,
      simulationNotice: notice,
    );
  }

  final String state;
  final String evidenceClass;
  final int assuranceLevel;
  final bool currentlyEffective;
  final String? providerCode;
  final String? issuedAt;
  final String? expiresAt;
  final String? revokedAt;
  final String? simulationNotice;
}

@immutable
class SimulatedVerificationModel {
  const SimulatedVerificationModel({
    required this.operationId,
    required this.outcome,
    required this.isSimulated,
    required this.currentlyEffective,
    this.issuedAt,
    this.expiresAt,
    this.simulationNotice,
  });

  factory SimulatedVerificationModel.fromJson(Map<String, dynamic> json) {
    final simMeta = json['simulation_metadata'];
    String? notice;
    if (simMeta is Map<String, dynamic>) {
      notice = (simMeta['disclaimer'] ?? simMeta['notice'] ?? simMeta['label'])
          as String?;
    }
    return SimulatedVerificationModel(
      operationId: json['operation_id'] as String? ?? '',
      outcome: json['outcome'] as String? ?? 'rejected',
      isSimulated: json['is_simulated'] as bool? ?? true,
      currentlyEffective: json['currently_effective'] as bool? ?? false,
      issuedAt: json['issued_at'] as String?,
      expiresAt: json['expires_at'] as String?,
      simulationNotice: notice,
    );
  }

  final String operationId;
  final String outcome;
  final bool isSimulated;
  final bool currentlyEffective;
  final String? issuedAt;
  final String? expiresAt;
  final String? simulationNotice;
}

@immutable
class DeletionReceiptModel {
  const DeletionReceiptModel({
    required this.deletionRequestId,
    required this.accountStatus,
    required this.requestedAt,
  });

  factory DeletionReceiptModel.fromJson(Map<String, dynamic> json) {
    return DeletionReceiptModel(
      deletionRequestId: json['deletion_request_id'] as String? ?? '',
      accountStatus: json['account_status'] as String? ?? 'deletion_requested',
      requestedAt: json['requested_at'] as String? ?? '',
    );
  }

  final String deletionRequestId;
  final String accountStatus;
  final String requestedAt;
}
