import 'package:flutter/foundation.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';

/// Answer status aligned with backend `AssistantStatus` contract.
enum AssistantAnswerStatus {
  groundedAnswer('grounded_answer'),
  syntheticDemonstration('synthetic_demonstration'),
  insufficientInformation('insufficient_information'),
  retrievalUnavailable('retrieval_unavailable'),
  sensitiveInputRejected('sensitive_input_rejected'),
  unsupportedRequest('unsupported_request'),
  providerUnavailable('provider_unavailable'),
  invalidProviderResponse('invalid_provider_response'),
  unknown('unknown');

  const AssistantAnswerStatus(this.wireValue);
  final String wireValue;

  static AssistantAnswerStatus fromWire(String? value) {
    for (final status in AssistantAnswerStatus.values) {
      if (status.wireValue == value) {
        return status;
      }
    }
    return AssistantAnswerStatus.unknown;
  }

  bool get isRefusalOrWarning =>
      this == AssistantAnswerStatus.sensitiveInputRejected ||
      this == AssistantAnswerStatus.unsupportedRequest ||
      this == AssistantAnswerStatus.insufficientInformation ||
      this == AssistantAnswerStatus.retrievalUnavailable ||
      this == AssistantAnswerStatus.providerUnavailable ||
      this == AssistantAnswerStatus.invalidProviderResponse;
}

/// Source citation aligned with backend `Citation` contract.
@immutable
class AssistantCitation {
  const AssistantCitation({
    required this.citationId,
    required this.segmentId,
    required this.knowledgeId,
    required this.contentVersion,
    required this.sourceId,
    required this.sourceTitle,
    required this.sourceUrl,
    required this.verificationDate,
    required this.contentLanguage,
    required this.requestedLanguage,
    required this.languageFallback,
    required this.classification,
    required this.isSyntheticDemo,
  });

  factory AssistantCitation.fromJson(Map<String, dynamic> json) {
    return AssistantCitation(
      citationId: json['citation_id'] as String? ?? '',
      segmentId: json['segment_id'] as String? ?? '',
      knowledgeId: json['knowledge_id'] as String? ?? '',
      contentVersion: (json['content_version'] as num?)?.toInt() ?? 1,
      sourceId: json['source_id'] as String? ?? '',
      sourceTitle: json['source_title'] as String? ?? '',
      sourceUrl: json['source_url'] as String? ?? '',
      verificationDate: json['verification_date'] as String? ?? '',
      contentLanguage: json['content_language'] as String? ?? 'en',
      requestedLanguage: json['requested_language'] as String? ?? 'en',
      languageFallback: json['language_fallback'] as bool? ?? false,
      classification: json['classification'] as String? ?? 'synthetic_demo',
      isSyntheticDemo: json['is_synthetic_demo'] as bool? ?? true,
    );
  }

  final String citationId;
  final String segmentId;
  final String knowledgeId;
  final int contentVersion;
  final String sourceId;
  final String sourceTitle;
  final String sourceUrl;
  final String verificationDate;
  final String contentLanguage;
  final String requestedLanguage;
  final bool languageFallback;
  final String classification;
  final bool isSyntheticDemo;
}

/// Grounded or simulated answer returned by an `AssistantRepository`.
@immutable
class AssistantAnswer {
  const AssistantAnswer({
    required this.answer,
    required this.language,
    required this.status,
    this.citations = const <AssistantCitation>[],
    this.limitations = const <String>[],
    this.isDemonstration = true,
    this.suggestedServiceId,
    this.suggestedServiceTitle,
    this.suggestedDepartment,
    this.isFreeService,
  });

  factory AssistantAnswer.fromJson(Map<String, dynamic> json) {
    final answer = json['answer'];
    final status = AssistantAnswerStatus.fromWire(
      json['status'] is String ? json['status'] as String : null,
    );
    if (answer is! String ||
        answer.trim().isEmpty ||
        !const ['en', 'si', 'ta'].contains(json['language']) ||
        status == AssistantAnswerStatus.unknown ||
        json['is_demonstration'] is! bool ||
        json['citations'] is! List ||
        json['limitations'] is! List) {
      _invalidAssistantResponse();
    }
    for (final citation in json['citations'] as List) {
      if (citation is! Map<String, dynamic>) _invalidAssistantResponse();
      for (final key in const [
        'citation_id',
        'segment_id',
        'knowledge_id',
        'source_id',
        'source_title',
        'source_url',
        'content_language',
        'requested_language',
        'classification',
      ]) {
        if (citation[key] is! String || (citation[key] as String).isEmpty) {
          _invalidAssistantResponse();
        }
      }
      if (citation['content_version'] is! int ||
          (citation['content_version'] as int) < 1 ||
          citation['language_fallback'] is! bool ||
          citation['is_synthetic_demo'] is! bool ||
          (citation['verification_date'] != null &&
              citation['verification_date'] is! String)) {
        _invalidAssistantResponse();
      }
    }
    if ((json['limitations'] as List).any((item) => item is! String)) {
      _invalidAssistantResponse();
    }
    final hasAnswer = status == AssistantAnswerStatus.groundedAnswer ||
        status == AssistantAnswerStatus.syntheticDemonstration;
    if (hasAnswer && (json['citations'] as List).isEmpty) {
      _invalidAssistantResponse();
    }
    final suggestion = json['suggested_service_id'];
    if (suggestion != null &&
        (suggestion is! String ||
            !RegExp(r'^[a-z0-9_-]{1,100}$').hasMatch(suggestion) ||
            !hasAnswer)) {
      _invalidAssistantResponse();
    }
    final rawCitations =
        json['citations'] as List<dynamic>? ?? const <dynamic>[];
    final rawLimitations =
        json['limitations'] as List<dynamic>? ?? const <dynamic>[];
    return AssistantAnswer(
      answer: json['answer'] as String? ?? '',
      language: json['language'] as String? ?? 'en',
      status: AssistantAnswerStatus.fromWire(json['status'] as String?),
      citations: rawCitations
          .whereType<Map<String, dynamic>>()
          .map(AssistantCitation.fromJson)
          .toList(growable: false),
      limitations:
          rawLimitations.map((item) => item.toString()).toList(growable: false),
      isDemonstration: json['is_demonstration'] as bool? ?? true,
      suggestedServiceId: json['suggested_service_id'] as String?,
      suggestedServiceTitle: json['suggested_service_title'] as String?,
      suggestedDepartment: json['suggested_department'] as String?,
      isFreeService: json['is_free_service'] as bool?,
    );
  }

  final String answer;
  final String language;
  final AssistantAnswerStatus status;
  final List<AssistantCitation> citations;
  final List<String> limitations;
  final bool isDemonstration;
  final String? suggestedServiceId;
  final String? suggestedServiceTitle;
  final String? suggestedDepartment;
  final bool? isFreeService;
}

Never _invalidAssistantResponse() => throw const AppException(
      code: ApiErrorCode.httpError,
      message: 'The server returned an invalid assistant response.',
    );

/// Chat timeline entry rendered in `AssistantScreen`.
@immutable
class AssistantMessage {
  const AssistantMessage({
    required this.id,
    required this.isUser,
    required this.text,
    required this.createdAt,
    this.answer,
    this.isError = false,
    this.retryQuestion,
  });

  final String id;
  final bool isUser;
  final String text;
  final DateTime createdAt;
  final AssistantAnswer? answer;
  final bool isError;
  final String? retryQuestion;
}

/// Quick prompt chip displayed above the GovAI conversation.
@immutable
class AssistantQuickPrompt {
  const AssistantQuickPrompt({
    required this.id,
    required this.label,
    required this.question,
    this.serviceId,
  });

  final String id;
  final String label;
  final String question;
  final String? serviceId;
}
