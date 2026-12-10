import 'package:flutter/foundation.dart';

typedef FormScalar = Object?;

String _text(Object? value, [String fallback = '']) =>
    value is String ? value : fallback;
int _integer(Object? value, [int fallback = 0]) =>
    value is num ? value.toInt() : fallback;
bool _boolean(Object? value, [bool fallback = false]) =>
    value is bool ? value : fallback;
Map<String, dynamic> _object(Object? value) => value is Map<Object?, Object?>
    ? Map<String, dynamic>.fromEntries(value.entries
        .where((entry) => entry.key is String)
        .map((entry) => MapEntry(entry.key as String, entry.value)))
    : const {};
List<Map<String, dynamic>> _objects(Object? value) => value is List
    ? value
        .whereType<Map<Object?, Object?>>()
        .map(_object)
        .toList(growable: false)
    : const [];
DateTime? _date(Object? value) =>
    value is String ? DateTime.tryParse(value)?.toLocal() : null;

String localizedValue(Object? values, String language) {
  final map = _object(values);
  return _text(map[language], _text(map['en']));
}

@immutable
class FormOptionModel {
  const FormOptionModel({required this.value, required this.labels});
  factory FormOptionModel.fromJson(Map<String, dynamic> json) =>
      FormOptionModel(
          value: _text(json['value']), labels: _object(json['labels']));
  final String value;
  final Map<String, dynamic> labels;
  String label(String language) => localizedValue(labels, language);
}

@immutable
class FormConditionModel {
  const FormConditionModel({
    required this.fieldId,
    required this.operator,
    required this.value,
  });
  factory FormConditionModel.fromJson(Map<String, dynamic> json) =>
      FormConditionModel(
        fieldId: _text(json['field_id']),
        operator: _text(json['operator']),
        value: json['value'],
      );
  final String fieldId;
  final String operator;
  final FormScalar value;
}

@immutable
class FormFieldModel {
  const FormFieldModel({
    required this.fieldId,
    required this.fieldType,
    required this.labels,
    required this.helpText,
    required this.required,
    required this.options,
    this.minLength,
    this.maxLength,
    this.minimum,
    this.maximum,
    this.visibleWhen,
  });
  factory FormFieldModel.fromJson(Map<String, dynamic> json) => FormFieldModel(
        fieldId: _text(json['field_id']),
        fieldType: _text(json['field_type']),
        labels: _object(json['labels']),
        helpText: _object(json['help_text']),
        required: _boolean(json['required']),
        options: _objects(json['options'])
            .map(FormOptionModel.fromJson)
            .toList(growable: false),
        minLength: json['min_length'] is num
            ? (json['min_length'] as num).toInt()
            : null,
        maxLength: json['max_length'] is num
            ? (json['max_length'] as num).toInt()
            : null,
        minimum: json['minimum'] is num ? json['minimum'] as num : null,
        maximum: json['maximum'] is num ? json['maximum'] as num : null,
        visibleWhen: json['visible_when'] is Map
            ? FormConditionModel.fromJson(_object(json['visible_when']))
            : null,
      );
  final String fieldId;
  final String fieldType;
  final Map<String, dynamic> labels;
  final Map<String, dynamic> helpText;
  final bool required;
  final List<FormOptionModel> options;
  final int? minLength;
  final int? maxLength;
  final num? minimum;
  final num? maximum;
  final FormConditionModel? visibleWhen;
  String label(String language) => localizedValue(labels, language);
  String help(String language) => localizedValue(helpText, language);
}

@immutable
class FormSectionModel {
  const FormSectionModel({
    required this.sectionId,
    required this.order,
    required this.titles,
    required this.fieldIds,
  });
  factory FormSectionModel.fromJson(Map<String, dynamic> json) =>
      FormSectionModel(
        sectionId: _text(json['section_id']),
        order: _integer(json['order']),
        titles: _object(json['titles']),
        fieldIds: (json['field_ids'] as List? ?? const [])
            .whereType<String>()
            .toList(),
      );
  final String sectionId;
  final int order;
  final Map<String, dynamic> titles;
  final List<String> fieldIds;
  String title(String language) => localizedValue(titles, language);
}

@immutable
class FormTemplateModel {
  const FormTemplateModel({
    required this.templateId,
    required this.version,
    required this.serviceId,
    required this.titles,
    required this.sections,
    required this.fields,
    required this.disclaimers,
  });
  factory FormTemplateModel.fromJson(Map<String, dynamic> json) =>
      FormTemplateModel(
        templateId: _text(json['template_id']),
        version: _integer(json['version']),
        serviceId: _text(json['service_id']),
        titles: _object(json['titles']),
        sections: _objects(json['sections'])
            .map(FormSectionModel.fromJson)
            .toList(growable: false)
          ..sort((a, b) => a.order.compareTo(b.order)),
        fields: _objects(json['fields'])
            .map(FormFieldModel.fromJson)
            .toList(growable: false),
        disclaimers: _object(json['disclaimers']),
      );
  final String templateId;
  final int version;
  final String serviceId;
  final Map<String, dynamic> titles;
  final List<FormSectionModel> sections;
  final List<FormFieldModel> fields;
  final Map<String, dynamic> disclaimers;
  String title(String language) => localizedValue(titles, language);
  String disclaimer(String language) => localizedValue(disclaimers, language);
  FormFieldModel? field(String id) {
    for (final item in fields) {
      if (item.fieldId == id) return item;
    }
    return null;
  }
}

@immutable
class FormFieldErrorModel {
  const FormFieldErrorModel({required this.fieldId, required this.code});
  factory FormFieldErrorModel.fromJson(Map<String, dynamic> json) =>
      FormFieldErrorModel(
        fieldId: _text(json['field_id']),
        code: _text(json['code']),
      );
  final String fieldId;
  final String code;
}

@immutable
class FormValidationModel {
  const FormValidationModel({
    required this.valid,
    required this.normalizedValues,
    required this.errors,
  });
  factory FormValidationModel.fromJson(Map<String, dynamic> json) =>
      FormValidationModel(
        valid: _boolean(json['valid']),
        normalizedValues: _object(json['normalized_values']),
        errors: _objects(json['errors'])
            .map(FormFieldErrorModel.fromJson)
            .toList(growable: false),
      );
  final bool valid;
  final Map<String, dynamic> normalizedValues;
  final List<FormFieldErrorModel> errors;
}

@immutable
class SyntheticReferenceModel {
  const SyntheticReferenceModel({
    required this.referenceId,
    required this.documentId,
    required this.kind,
    required this.createdAt,
    required this.expiresAt,
  });
  factory SyntheticReferenceModel.fromJson(Map<String, dynamic> json) =>
      SyntheticReferenceModel(
        referenceId: _text(json['reference_id']),
        documentId: _text(json['document_id']),
        kind: _text(json['kind']),
        createdAt: _date(json['created_at']),
        expiresAt: _date(json['expires_at']),
      );
  final String referenceId;
  final String documentId;
  final String kind;
  final DateTime? createdAt;
  final DateTime? expiresAt;
}

@immutable
class ApplicationDocumentModel {
  const ApplicationDocumentModel({
    required this.documentId,
    required this.name,
    required this.description,
    required this.isMandatory,
    required this.sampleAvailable,
    required this.notes,
    required this.status,
    required this.reference,
    required this.sampleExtraction,
  });
  factory ApplicationDocumentModel.fromJson(Map<String, dynamic> json) =>
      ApplicationDocumentModel(
        documentId: _text(json['document_id']),
        name: _text(json['name']),
        description: json['description'] as String?,
        isMandatory: _boolean(json['is_mandatory']),
        sampleAvailable: _boolean(json['sample_available']),
        notes: json['notes'] as String?,
        status: _text(json['status'], 'missing'),
        reference: json['reference'] is Map
            ? SyntheticReferenceModel.fromJson(_object(json['reference']))
            : null,
        sampleExtraction: json['sample_extraction'] is Map
            ? _object(json['sample_extraction'])
            : null,
      );
  final String documentId;
  final String name;
  final String? description;
  final bool isMandatory;
  final bool sampleAvailable;
  final String? notes;
  final String status;
  final SyntheticReferenceModel? reference;
  final Map<String, dynamic>? sampleExtraction;
}

@immutable
class DocumentChecklistModel {
  const DocumentChecklistModel({
    required this.draftId,
    required this.draftVersion,
    required this.items,
    required this.missingRequiredIds,
    required this.qualityGuidance,
    required this.disclaimer,
    required this.catalogueRecordVersion,
    required this.sourceName,
    required this.sourceUrl,
    required this.verificationStatus,
    required this.lastReviewedDate,
  });
  factory DocumentChecklistModel.fromJson(Map<String, dynamic> json) =>
      DocumentChecklistModel(
        draftId: _text(json['draft_id']),
        draftVersion: _integer(json['draft_version']),
        items: _objects(json['items'])
            .map(ApplicationDocumentModel.fromJson)
            .toList(growable: false),
        missingRequiredIds:
            (json['missing_required_document_ids'] as List? ?? const [])
                .whereType<String>()
                .toList(growable: false),
        qualityGuidance: _object(json['quality_guidance']),
        disclaimer: _text(json['disclaimer']),
        catalogueRecordVersion: _integer(json['catalogue_record_version']),
        sourceName: _text(json['source_name']),
        sourceUrl: json['source_url'] as String?,
        verificationStatus: _text(json['verification_status']),
        lastReviewedDate: _text(json['last_reviewed_date']),
      );
  final String draftId;
  final int draftVersion;
  final List<ApplicationDocumentModel> items;
  final List<String> missingRequiredIds;
  final Map<String, dynamic> qualityGuidance;
  final String disclaimer;
  final int catalogueRecordVersion;
  final String sourceName;
  final String? sourceUrl;
  final String verificationStatus;
  final String lastReviewedDate;
}

@immutable
class ApplicationDraftModel {
  const ApplicationDraftModel({
    required this.id,
    required this.templateId,
    required this.templateVersion,
    required this.language,
    required this.answers,
    required this.status,
    required this.version,
    required this.documentProgress,
    required this.reviewConfirmation,
    required this.createdAt,
    required this.updatedAt,
    this.pendingSync = false,
  });
  factory ApplicationDraftModel.fromJson(Map<String, dynamic> json) =>
      ApplicationDraftModel(
        id: _text(json['draft_id']),
        templateId: _text(json['template_id']),
        templateVersion: _integer(json['template_version']),
        language: _text(json['language'], 'en'),
        answers: _object(json['answers']),
        status: _text(json['status'], 'draft'),
        version: _integer(json['version'], 1),
        documentProgress: _objects(json['document_progress']),
        reviewConfirmation: json['review_confirmation'] is Map
            ? _object(json['review_confirmation'])
            : null,
        createdAt: _date(json['created_at']),
        updatedAt: _date(json['updated_at']),
      );
  final String id;
  final String templateId;
  final int templateVersion;
  final String language;
  final Map<String, dynamic> answers;
  final String status;
  final int version;
  final List<Map<String, dynamic>> documentProgress;
  final Map<String, dynamic>? reviewConfirmation;
  final DateTime? createdAt;
  final DateTime? updatedAt;
  final bool pendingSync;

  ApplicationDraftModel copyWith({
    Map<String, dynamic>? answers,
    String? status,
    int? version,
    bool? pendingSync,
    DateTime? updatedAt,
  }) =>
      ApplicationDraftModel(
        id: id,
        templateId: templateId,
        templateVersion: templateVersion,
        language: language,
        answers: answers ?? this.answers,
        status: status ?? this.status,
        version: version ?? this.version,
        documentProgress: documentProgress,
        reviewConfirmation: reviewConfirmation,
        createdAt: createdAt,
        updatedAt: updatedAt ?? this.updatedAt,
        pendingSync: pendingSync ?? this.pendingSync,
      );
}

@immutable
class ApplicationReviewModel {
  const ApplicationReviewModel({
    required this.draftId,
    required this.draftVersion,
    required this.isComplete,
    required this.missingFieldIds,
    required this.invalidFields,
    required this.missingDocumentIds,
    required this.confirmationValid,
    required this.canConfirm,
    required this.disclaimer,
  });
  factory ApplicationReviewModel.fromJson(Map<String, dynamic> json) =>
      ApplicationReviewModel(
        draftId: _text(json['draft_id']),
        draftVersion: _integer(json['draft_version']),
        isComplete: _boolean(json['is_complete']),
        missingFieldIds: (json['missing_field_ids'] as List? ?? const [])
            .whereType<String>()
            .toList(),
        invalidFields: _objects(json['invalid_fields']),
        missingDocumentIds: (json['missing_document_ids'] as List? ?? const [])
            .whereType<String>()
            .toList(),
        confirmationValid: _boolean(json['confirmation_valid']),
        canConfirm: _boolean(json['can_confirm']),
        disclaimer: _text(json['disclaimer']),
      );
  final String draftId;
  final int draftVersion;
  final bool isComplete;
  final List<String> missingFieldIds;
  final List<Map<String, dynamic>> invalidFields;
  final List<String> missingDocumentIds;
  final bool confirmationValid;
  final bool canConfirm;
  final String disclaimer;
}

@immutable
class SimulatedReceiptModel {
  const SimulatedReceiptModel({
    required this.receiptId,
    required this.draftId,
    required this.serviceId,
    required this.templateId,
    required this.templateVersion,
    required this.language,
    required this.submittedDraftVersion,
    required this.status,
    required this.label,
    required this.activity,
    required this.createdAt,
    required this.updatedAt,
  });
  factory SimulatedReceiptModel.fromJson(Map<String, dynamic> json) =>
      SimulatedReceiptModel(
        receiptId: _text(json['receipt_id']),
        draftId: _text(json['draft_id']),
        serviceId: _text(json['service_id']),
        templateId: _text(json['template_id']),
        templateVersion: _integer(json['template_version']),
        language: _text(json['language'], 'en'),
        submittedDraftVersion: _integer(json['submitted_draft_version']),
        status: _text(json['status']),
        label: _text(json['label']),
        activity: _objects(json['activity']),
        createdAt: _date(json['created_at']),
        updatedAt: _date(json['updated_at']),
      );
  final String receiptId;
  final String draftId;
  final String serviceId;
  final String templateId;
  final int templateVersion;
  final String language;
  final int submittedDraftVersion;
  final String status;
  final String label;
  final List<Map<String, dynamic>> activity;
  final DateTime? createdAt;
  final DateTime? updatedAt;
}

@immutable
class TrackingItemModel {
  const TrackingItemModel({required this.receipt, required this.disclaimer});
  factory TrackingItemModel.fromJson(Map<String, dynamic> json) =>
      TrackingItemModel(
        receipt: SimulatedReceiptModel.fromJson(_object(json['receipt'])),
        disclaimer: _text(json['disclaimer']),
      );
  final SimulatedReceiptModel receipt;
  final String disclaimer;
}

@immutable
class WalletDocumentModel {
  const WalletDocumentModel({
    required this.draftId,
    required this.serviceId,
    required this.documentId,
    required this.referenceId,
    required this.createdAt,
    required this.expiresAt,
    required this.isExpired,
  });
  factory WalletDocumentModel.fromJson(Map<String, dynamic> json) =>
      WalletDocumentModel(
        draftId: _text(json['draft_id']),
        serviceId: _text(json['service_id']),
        documentId: _text(json['document_id']),
        referenceId: _text(json['reference_id']),
        createdAt: _date(json['created_at']),
        expiresAt: _date(json['expires_at']),
        isExpired: _boolean(json['is_expired']),
      );
  final String draftId;
  final String serviceId;
  final String documentId;
  final String referenceId;
  final DateTime? createdAt;
  final DateTime? expiresAt;
  final bool isExpired;
}

@immutable
class WalletModel {
  const WalletModel({
    required this.label,
    required this.disclaimer,
    required this.assurance,
    required this.receipts,
    required this.documents,
  });
  factory WalletModel.fromJson(Map<String, dynamic> json) => WalletModel(
        label: _text(json['label']),
        disclaimer: _text(json['disclaimer']),
        assurance: _object(json['assurance']),
        receipts: _objects(json['receipts'])
            .map(SimulatedReceiptModel.fromJson)
            .toList(growable: false),
        documents: _objects(json['documents'])
            .map(WalletDocumentModel.fromJson)
            .toList(growable: false),
      );
  final String label;
  final String disclaimer;
  final Map<String, dynamic> assurance;
  final List<SimulatedReceiptModel> receipts;
  final List<WalletDocumentModel> documents;
}

@immutable
class NotificationItemModel {
  const NotificationItemModel({
    required this.id,
    required this.kind,
    required this.title,
    required this.message,
    required this.createdAt,
    required this.isRead,
  });
  factory NotificationItemModel.fromJson(Map<String, dynamic> json) =>
      NotificationItemModel(
        id: _text(json['notification_id']),
        kind: _text(json['kind']),
        title: _text(json['title']),
        message: _text(json['message']),
        createdAt: _date(json['created_at']),
        isRead: _boolean(json['is_read']),
      );
  final String id;
  final String kind;
  final String title;
  final String message;
  final DateTime? createdAt;
  final bool isRead;
}

@immutable
class NotificationListModel {
  const NotificationListModel({
    required this.items,
    required this.unreadCount,
  });
  factory NotificationListModel.fromJson(Map<String, dynamic> json) =>
      NotificationListModel(
        items: _objects(json['items'])
            .map(NotificationItemModel.fromJson)
            .toList(growable: false),
        unreadCount: _integer(json['unread_count']),
      );
  final List<NotificationItemModel> items;
  final int unreadCount;
}

@immutable
class NotificationPreferencesModel {
  const NotificationPreferencesModel({
    required this.inAppEnabled,
    required this.applicationUpdates,
    required this.version,
  });
  factory NotificationPreferencesModel.fromJson(Map<String, dynamic> json) =>
      NotificationPreferencesModel(
        inAppEnabled: _boolean(json['in_app_enabled'], true),
        applicationUpdates: _boolean(json['application_updates'], true),
        version: _integer(json['version'], 1),
      );
  final bool inAppEnabled;
  final bool applicationUpdates;
  final int version;
}

@immutable
class SavedJourneyModel {
  const SavedJourneyModel({
    required this.id,
    required this.preview,
    required this.completedSteps,
    required this.checkedDocumentIds,
    required this.status,
    required this.version,
  });
  factory SavedJourneyModel.fromJson(Map<String, dynamic> json) =>
      SavedJourneyModel(
        id: _text(json['journey_id']),
        preview: _object(json['preview']),
        completedSteps: (json['completed_step_numbers'] as List? ?? const [])
            .whereType<num>()
            .map((v) => v.toInt())
            .toSet(),
        checkedDocumentIds: (json['checked_document_ids'] as List? ?? const [])
            .whereType<String>()
            .toSet(),
        status: _text(json['status'], 'not_started'),
        version: _integer(json['version'], 1),
      );
  final String id;
  final Map<String, dynamic> preview;
  final Set<int> completedSteps;
  final Set<String> checkedDocumentIds;
  final String status;
  final int version;
}
