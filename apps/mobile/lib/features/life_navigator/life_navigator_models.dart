import 'package:flutter/foundation.dart';

/// Life-event categories aligned with backend `LifeEventCategory`.
enum LifeEventCategory {
  civilRegistration('civil_registration'),
  identityAndTravel('identity_and_travel'),
  socialWelfare('social_welfare'),
  unknown('unknown');

  const LifeEventCategory(this.wireValue);
  final String wireValue;

  static LifeEventCategory fromWire(String? value) {
    for (final category in LifeEventCategory.values) {
      if (category.wireValue == value) {
        return category;
      }
    }
    return LifeEventCategory.unknown;
  }
}

/// Option inside a quick clarification question on `LifeNavigatorScreen`.
@immutable
class LifeEventQuestionOption {
  const LifeEventQuestionOption({
    required this.optionId,
    required this.label,
  });

  final String optionId;
  final String label;
}

/// Informational clarification question to tailor next-step guidance.
@immutable
class LifeEventClarificationQuestion {
  const LifeEventClarificationQuestion({
    required this.questionId,
    required this.prompt,
    required this.options,
  });

  final String questionId;
  final String prompt;
  final List<LifeEventQuestionOption> options;
}

/// Life event summary aligned with backend `LifeEventResponse`.
@immutable
class LifeEventModel {
  const LifeEventModel({
    required this.eventId,
    required this.category,
    required this.title,
    required this.description,
    required this.recommendedServiceIds,
    required this.selectedLanguage,
    required this.fallbackApplied,
    this.clarificationQuestions = const <LifeEventClarificationQuestion>[],
  });

  factory LifeEventModel.fromJson(Map<String, dynamic> json) {
    final rawIds =
        json['recommended_service_ids'] as List<dynamic>? ?? const <dynamic>[];
    return LifeEventModel(
      eventId: json['event_id'] as String? ?? '',
      category: LifeEventCategory.fromWire(json['category'] as String?),
      title: json['title'] as String? ?? '',
      description: json['description'] as String? ?? '',
      recommendedServiceIds: rawIds
          .where((e) => e != null)
          .map((e) => e.toString().trim())
          .where((s) => s.isNotEmpty)
          .toList(growable: false),
      selectedLanguage: json['selected_language'] as String? ?? 'en',
      fallbackApplied: json['fallback_applied'] as bool? ?? false,
    );
  }

  final String eventId;
  final LifeEventCategory category;
  final String title;
  final String description;
  final List<String> recommendedServiceIds;
  final String selectedLanguage;
  final bool fallbackApplied;
  final List<LifeEventClarificationQuestion> clarificationQuestions;
}

/// Required document summary shown inside a recommended service card.
@immutable
class LifeNavigatorDocumentItem {
  const LifeNavigatorDocumentItem({
    required this.documentId,
    required this.name,
    this.isMandatory = true,
  });

  final String documentId;
  final String name;
  final bool isMandatory;
}

/// Recommended public service aligned with backend `LifeNavigatorServiceRecommendation`.
@immutable
class LifeNavigatorRecommendedService {
  const LifeNavigatorRecommendedService({
    required this.serviceId,
    required this.title,
    required this.description,
    required this.departmentId,
    required this.verificationStatus,
    required this.isDemo,
    required this.requiredDocumentIds,
    required this.applicationStepCount,
    this.departmentName = '',
    this.whyRelevant = '',
    this.requiredDocuments = const <LifeNavigatorDocumentItem>[],
    this.nextActions = const <String>[],
  });

  factory LifeNavigatorRecommendedService.fromJson(Map<String, dynamic> json) {
    final rawDocIds =
        json['required_document_ids'] as List<dynamic>? ?? const <dynamic>[];
    final docIds = rawDocIds
        .where((e) => e != null)
        .map((e) => e.toString().trim())
        .where((s) => s.isNotEmpty)
        .toList(growable: false);
    final rawSteps = (json['application_step_count'] as num?)?.toInt() ?? 0;

    return LifeNavigatorRecommendedService(
      serviceId: json['service_id'] as String? ?? '',
      title: json['title'] as String? ?? '',
      description: json['description'] as String? ?? '',
      departmentId: json['department_id'] as String? ?? '',
      verificationStatus:
          json['verification_status'] as String? ?? 'unverified',
      isDemo: json['is_demo'] as bool? ?? true,
      requiredDocumentIds: docIds,
      applicationStepCount: rawSteps < 0 ? 0 : rawSteps,
      departmentName: json['department_name'] as String? ?? '',
      whyRelevant: json['why_relevant'] as String? ?? '',
      requiredDocuments: const <LifeNavigatorDocumentItem>[],
    );
  }

  final String serviceId;
  final String title;
  final String description;
  final String departmentId;
  final String verificationStatus;
  final bool isDemo;
  final List<String> requiredDocumentIds;
  final int applicationStepCount;
  final String departmentName;
  final String whyRelevant;
  final List<LifeNavigatorDocumentItem> requiredDocuments;
  final List<String> nextActions;
}

/// Result returned by `LifeNavigatorRepository` for event selection or detection.
@immutable
class LifeNavigatorGuidanceResult {
  const LifeNavigatorGuidanceResult({
    required this.query,
    required this.matchedEvents,
    required this.recommendedServices,
    required this.selectedLanguage,
    required this.fallbackApplied,
    required this.disclaimer,
    this.isSimulated = true,
    this.privacyWarningTriggered = false,
  });

  factory LifeNavigatorGuidanceResult.fromJson(Map<String, dynamic> json) {
    final rawEvents = json['items'] as List<dynamic>? ?? const <dynamic>[];
    final rawServices =
        json['recommended_services'] as List<dynamic>? ?? const <dynamic>[];
    final services = rawServices
        .whereType<Map<String, dynamic>>()
        .map(LifeNavigatorRecommendedService.fromJson)
        .toList(growable: false);
    final isSimulated = json['is_simulated'] as bool? ??
        services.any((service) => service.isDemo);

    return LifeNavigatorGuidanceResult(
      query: json['query'] as String? ?? '',
      matchedEvents: rawEvents
          .whereType<Map<String, dynamic>>()
          .map(LifeEventModel.fromJson)
          .toList(growable: false),
      recommendedServices: services,
      selectedLanguage: json['selected_language'] as String? ?? 'en',
      fallbackApplied: json['fallback_applied'] as bool? ?? false,
      disclaimer: json['disclaimer'] as String? ?? '',
      isSimulated: isSimulated,
    );
  }

  final String query;
  final List<LifeEventModel> matchedEvents;
  final List<LifeNavigatorRecommendedService> recommendedServices;
  final String selectedLanguage;
  final bool fallbackApplied;
  final String disclaimer;
  final bool isSimulated;
  final bool privacyWarningTriggered;
}
