import 'package:flutter/foundation.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';

enum JourneySourceVerificationStatus {
  verifiedOfficial,
  syntheticDemo,
  unverified,
  unknown,
}

enum JourneyMissingInformation {
  applicationSteps,
  requiredDocuments,
  sourceReferences,
  unknown,
}

@immutable
class JourneySourceReference {
  const JourneySourceReference({
    required this.title,
    required this.url,
    required this.accessedDate,
  });

  final String title;
  final String url;
  final String accessedDate;
}

@immutable
class JourneyProvenance {
  JourneyProvenance({
    required this.sourceName,
    required this.sourceUrl,
    required this.lastReviewedDate,
    required this.reviewDueDate,
    required this.verificationStatus,
    required List<JourneySourceReference> sourceReferences,
  }) : sourceReferences =
            List<JourneySourceReference>.unmodifiable(sourceReferences);

  final String sourceName;
  final String? sourceUrl;
  final String lastReviewedDate;
  final String? reviewDueDate;
  final JourneySourceVerificationStatus verificationStatus;
  final List<JourneySourceReference> sourceReferences;
}

@immutable
class JourneyServiceSummary {
  const JourneyServiceSummary({
    required this.serviceId,
    required this.title,
    required this.departmentName,
    required this.sourceName,
    required this.sourceUrl,
    required this.lastReviewedDate,
    required this.verificationStatus,
    this.departmentId = '',
    this.description = '',
    this.recordVersion = 1,
    this.isDemo = false,
  });

  final String serviceId;
  final String departmentId;
  final String title;
  final String description;
  final String departmentName;
  final String sourceName;
  final String? sourceUrl;
  final String lastReviewedDate;
  final int recordVersion;
  final JourneySourceVerificationStatus verificationStatus;
  final bool isDemo;
}

@immutable
class JourneyStep {
  const JourneyStep({
    required this.order,
    required this.title,
    required this.description,
  });

  final int order;
  final String title;
  final String description;
}

@immutable
class JourneyDocument {
  const JourneyDocument({
    required this.documentId,
    required this.name,
    required this.isMandatory,
    this.description,
    this.notes,
    this.sampleAvailable = false,
  });

  final String documentId;
  final String name;
  final String? description;
  final bool isMandatory;
  final bool sampleAvailable;
  final String? notes;
}

@immutable
class JourneyPreview {
  JourneyPreview({
    required this.previewReference,
    required this.service,
    required List<JourneyStep> steps,
    required List<JourneyDocument> requiredDocuments,
    required this.selectedLanguage,
    required this.fallbackApplied,
    required this.isSyntheticDemo,
    required this.isPersistent,
    required List<JourneyMissingInformation> missingInformation,
    this.provenance,
    this.verificationStatus = JourneySourceVerificationStatus.unknown,
    this.disclaimer = '',
  })  : steps = List<JourneyStep>.unmodifiable(steps),
        requiredDocuments =
            List<JourneyDocument>.unmodifiable(requiredDocuments),
        missingInformation =
            List<JourneyMissingInformation>.unmodifiable(missingInformation);

  /// Backend `preview_id`; this is a reference, never a saved journey ID.
  final String previewReference;
  final JourneyServiceSummary service;
  final List<JourneyStep> steps;
  final List<JourneyDocument> requiredDocuments;
  final String selectedLanguage;
  final bool fallbackApplied;
  final bool isSyntheticDemo;
  final bool isPersistent;
  final JourneySourceVerificationStatus verificationStatus;
  final JourneyProvenance? provenance;
  final String disclaimer;
  final List<JourneyMissingInformation> missingInformation;

  factory JourneyPreview.fromJson(Map<String, dynamic> json) {
    _validateJourneyPreview(json);
    final serviceJson = _mapValue(json['service']) ?? const <String, dynamic>{};
    final provenanceJson = _mapValue(json['provenance']);
    final serviceStatus =
        _verificationStatus(serviceJson['verification_status']);
    final provenance = provenanceJson == null
        ? null
        : JourneyProvenance(
            sourceName: _stringValue(provenanceJson['source_name']),
            sourceUrl: _nullableString(provenanceJson['source_url']),
            lastReviewedDate:
                _stringValue(provenanceJson['last_reviewed_date']),
            reviewDueDate: _nullableString(provenanceJson['review_due_date']),
            verificationStatus:
                _verificationStatus(provenanceJson['verification_status']),
            sourceReferences: _listValue(provenanceJson['source_references'])
                .map(_mapValue)
                .whereType<Map<String, dynamic>>()
                .map(
                  (reference) => JourneySourceReference(
                    title: _stringValue(reference['title']),
                    url: _stringValue(reference['url']),
                    accessedDate: _stringValue(reference['accessed_date']),
                  ),
                )
                .toList(growable: false),
          );

    return JourneyPreview(
      previewReference: _stringValue(json['preview_id']),
      isPersistent: json['persistent'] == true,
      service: JourneyServiceSummary(
        serviceId: _stringValue(serviceJson['service_id']),
        departmentId: _stringValue(serviceJson['department_id']),
        departmentName: _stringValue(serviceJson['department_name']),
        title: _stringValue(serviceJson['title']),
        description: _stringValue(serviceJson['description']),
        recordVersion: _intValue(serviceJson['record_version']),
        verificationStatus: serviceStatus,
        isDemo: serviceJson['is_demo'] == true,
        sourceName: provenance?.sourceName ?? '',
        sourceUrl: provenance?.sourceUrl,
        lastReviewedDate: provenance?.lastReviewedDate ?? '',
      ),
      steps: _listValue(json['steps'])
          .map(_mapValue)
          .whereType<Map<String, dynamic>>()
          .map(
            (step) => JourneyStep(
              order: _intValue(step['step_number']),
              title: _stringValue(step['title']),
              description: _stringValue(step['description']),
            ),
          )
          .toList(growable: false),
      requiredDocuments: _listValue(json['required_documents'])
          .map(_mapValue)
          .whereType<Map<String, dynamic>>()
          .map(
            (document) => JourneyDocument(
              documentId: _stringValue(document['document_id']),
              name: _stringValue(document['name']),
              description: _nullableString(document['description']),
              isMandatory: document['is_mandatory'] == true,
              sampleAvailable: document['sample_available'] == true,
              notes: _nullableString(document['notes']),
            ),
          )
          .toList(growable: false),
      selectedLanguage: _stringValue(json['selected_language']),
      fallbackApplied: json['fallback_applied'] == true,
      isSyntheticDemo: json['is_demo'] == true,
      verificationStatus: _verificationStatus(
        provenanceJson?['verification_status'] ??
            serviceJson['verification_status'],
      ),
      provenance: provenance,
      disclaimer: _stringValue(json['disclaimer']),
      missingInformation: _listValue(json['missing_information'])
          .whereType<String>()
          .map(_missingInformation)
          .toList(growable: false),
    );
  }
}

void _validateJourneyPreview(Map<String, dynamic> json) {
  _requiredNonEmptyString(json, 'preview_id');
  if (json['persistent'] != false) _invalidJourneyResponse();

  final service = _requiredMap(json, 'service');
  final serviceId = _requiredNonEmptyString(service, 'service_id');
  if (!RegExp(r'^[a-z0-9_-]{1,100}$').hasMatch(serviceId)) {
    _invalidJourneyResponse();
  }
  _requiredNonEmptyString(service, 'department_id');
  _requiredString(service, 'department_name');
  _requiredString(service, 'title');
  _requiredString(service, 'description');
  _requiredPositiveInt(service, 'record_version');
  _requiredVerificationStatus(service, 'verification_status');
  _requiredBool(service, 'is_demo');

  final steps = _requiredList(json, 'steps');
  var previousStepNumber = 0;
  for (final item in steps) {
    final step = _requiredMapValue(item);
    final stepNumber = _requiredPositiveInt(step, 'step_number');
    if (stepNumber <= previousStepNumber) _invalidJourneyResponse();
    previousStepNumber = stepNumber;
    _requiredString(step, 'title');
    _requiredString(step, 'description');
  }

  final documents = _requiredList(json, 'required_documents');
  for (final item in documents) {
    final document = _requiredMapValue(item);
    _requiredNonEmptyString(document, 'document_id');
    _requiredString(document, 'name');
    _requiredNullableString(document, 'description');
    _requiredBool(document, 'is_mandatory');
    _requiredBool(document, 'sample_available');
    _requiredNullableString(document, 'notes');
  }

  final language = _requiredNonEmptyString(json, 'selected_language');
  if (!const {'en', 'si', 'ta'}.contains(language)) _invalidJourneyResponse();
  _requiredBool(json, 'fallback_applied');

  final provenance = _requiredMap(json, 'provenance');
  _requiredString(provenance, 'source_name');
  _requiredNullableString(provenance, 'source_url');
  _requiredDateString(provenance, 'last_reviewed_date');
  _requiredNullableDateString(provenance, 'review_due_date');
  _requiredVerificationStatus(provenance, 'verification_status');
  for (final item in _requiredList(provenance, 'source_references')) {
    final reference = _requiredMapValue(item);
    _requiredString(reference, 'title');
    _requiredString(reference, 'url');
    _requiredDateString(reference, 'accessed_date');
  }

  final isDemo = _requiredBool(json, 'is_demo');
  final synthetic = service['verification_status'] == 'synthetic_demo';
  if (service['verification_status'] != provenance['verification_status'] ||
      isDemo != (service['is_demo'] == true || synthetic)) {
    _invalidJourneyResponse();
  }
  _requiredNonEmptyString(json, 'disclaimer');
  final missingInformation = _requiredList(json, 'missing_information');
  for (final code in missingInformation) {
    if (code is! String) _invalidJourneyResponse();
  }
  if ((documents.isEmpty &&
          !missingInformation.contains('required_documents')) ||
      (steps.isEmpty && !missingInformation.contains('application_steps'))) {
    _invalidJourneyResponse();
  }
}

Map<String, dynamic> _requiredMap(Map<String, dynamic> json, String key) {
  final value = _mapValue(json[key]);
  if (value == null) _invalidJourneyResponse();
  return value;
}

Map<String, dynamic> _requiredMapValue(Object? value) {
  final result = _mapValue(value);
  if (result == null) _invalidJourneyResponse();
  return result;
}

List<Object?> _requiredList(Map<String, dynamic> json, String key) {
  final value = json[key];
  if (value is! List) _invalidJourneyResponse();
  return value.cast<Object?>();
}

String _requiredString(Map<String, dynamic> json, String key) {
  final value = json[key];
  if (value is! String) _invalidJourneyResponse();
  return value;
}

String _requiredNonEmptyString(Map<String, dynamic> json, String key) {
  final value = _requiredString(json, key);
  if (value.isEmpty) _invalidJourneyResponse();
  return value;
}

String? _requiredNullableString(Map<String, dynamic> json, String key) {
  if (!json.containsKey(key)) _invalidJourneyResponse();
  final value = json[key];
  if (value != null && value is! String) _invalidJourneyResponse();
  return value is String ? value : null;
}

String _requiredDateString(Map<String, dynamic> json, String key) {
  final value = _requiredString(json, key);
  final parsed = DateTime.tryParse(value);
  if (parsed == null ||
      !RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(value) ||
      parsed.toIso8601String().substring(0, 10) != value) {
    _invalidJourneyResponse();
  }
  return value;
}

String? _requiredNullableDateString(Map<String, dynamic> json, String key) {
  final value = _requiredNullableString(json, key);
  if (value == null) return null;
  final parsed = DateTime.tryParse(value);
  if (parsed == null ||
      !RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(value) ||
      parsed.toIso8601String().substring(0, 10) != value) {
    _invalidJourneyResponse();
  }
  return value;
}

int _requiredPositiveInt(Map<String, dynamic> json, String key) {
  final value = json[key];
  if (value is! int || value < 1) _invalidJourneyResponse();
  return value;
}

bool _requiredBool(Map<String, dynamic> json, String key) {
  final value = json[key];
  if (value is! bool) _invalidJourneyResponse();
  return value;
}

JourneySourceVerificationStatus _requiredVerificationStatus(
  Map<String, dynamic> json,
  String key,
) {
  final value = json[key];
  if (value is! String ||
      !const {'verified_official', 'synthetic_demo', 'unverified'}
          .contains(value)) {
    _invalidJourneyResponse();
  }
  return _verificationStatus(value);
}

Never _invalidJourneyResponse() => throw const AppException(
      code: ApiErrorCode.httpError,
      message: 'The server returned an invalid journey preview.',
    );

Map<String, dynamic>? _mapValue(Object? value) {
  if (value is! Map) return null;
  return Map<String, dynamic>.fromEntries(
    value.entries
        .where((entry) => entry.key is String)
        .map((entry) => MapEntry(entry.key as String, entry.value)),
  );
}

List<Object?> _listValue(Object? value) =>
    value is List ? value.cast<Object?>() : const <Object?>[];

String _stringValue(Object? value) => value is String ? value : '';

String? _nullableString(Object? value) => value is String ? value : null;

int _intValue(Object? value) => value is int ? value : 0;

JourneySourceVerificationStatus _verificationStatus(Object? value) =>
    switch (value) {
      'verified_official' => JourneySourceVerificationStatus.verifiedOfficial,
      'synthetic_demo' => JourneySourceVerificationStatus.syntheticDemo,
      'unverified' => JourneySourceVerificationStatus.unverified,
      _ => JourneySourceVerificationStatus.unknown,
    };

JourneyMissingInformation _missingInformation(String value) => switch (value) {
      'application_steps' => JourneyMissingInformation.applicationSteps,
      'required_documents' => JourneyMissingInformation.requiredDocuments,
      'source_references' => JourneyMissingInformation.sourceReferences,
      _ => JourneyMissingInformation.unknown,
    };
