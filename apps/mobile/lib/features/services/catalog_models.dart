import 'package:flutter/foundation.dart';

@immutable
class SourceReference {
  const SourceReference({
    required this.title,
    required this.url,
    required this.accessedDate,
  });

  factory SourceReference.fromJson(Map<String, dynamic> json) {
    return SourceReference(
      title: json['title'] as String? ?? '',
      url: json['url'] as String? ?? '',
      accessedDate: json['accessed_date'] as String? ?? '',
    );
  }

  final String title;
  final String url;
  final String accessedDate;
}

@immutable
class SourceMetadata {
  const SourceMetadata({
    required this.sourceName,
    this.sourceUrl,
    required this.lastReviewedDate,
    required this.verificationStatus,
    this.effectiveDate,
    this.reviewDueDate,
    required this.disclaimer,
    this.sourceReferences = const [],
  });

  factory SourceMetadata.fromJson(Map<String, dynamic> json) {
    final refs = (json['source_references'] as List<dynamic>? ?? const [])
        .whereType<Map<String, dynamic>>()
        .map(SourceReference.fromJson)
        .toList(growable: false);
    return SourceMetadata(
      sourceName: json['source_name'] as String? ?? '',
      sourceUrl: json['source_url'] as String?,
      lastReviewedDate: json['last_reviewed_date'] as String? ?? '',
      verificationStatus:
          json['verification_status'] as String? ?? 'unverified',
      effectiveDate: json['effective_date'] as String?,
      reviewDueDate: json['review_due_date'] as String?,
      disclaimer: json['disclaimer'] as String? ?? '',
      sourceReferences: refs,
    );
  }

  final String sourceName;
  final String? sourceUrl;
  final String lastReviewedDate;
  final String verificationStatus;
  final String? effectiveDate;
  final String? reviewDueDate;
  final String disclaimer;
  final List<SourceReference> sourceReferences;
}

@immutable
class Department {
  const Department({
    required this.departmentId,
    required this.code,
    required this.name,
    required this.description,
    this.contactEmail,
    this.contactPhone,
    this.officialWebsite,
    this.officeAddress,
    required this.sourceName,
    this.sourceUrl,
    required this.verificationStatus,
    required this.lastReviewedDate,
    this.reviewDueDate,
    required this.selectedLanguage,
    required this.fallbackApplied,
    this.isOfflineCopy = false,
    this.cachedAt,
  });

  factory Department.fromJson(Map<String, dynamic> json) {
    return Department(
      departmentId: json['department_id'] as String? ?? '',
      code: json['code'] as String? ?? '',
      name: json['name'] as String? ?? '',
      description: json['description'] as String? ?? '',
      contactEmail: json['contact_email'] as String?,
      contactPhone: json['contact_phone'] as String?,
      officialWebsite: json['official_website'] as String?,
      officeAddress: json['office_address'] as String?,
      sourceName: json['source_name'] as String? ?? '',
      sourceUrl: json['source_url'] as String?,
      verificationStatus:
          json['verification_status'] as String? ?? 'unverified',
      lastReviewedDate: json['last_reviewed_date'] as String? ?? '',
      reviewDueDate: json['review_due_date'] as String?,
      selectedLanguage: json['selected_language'] as String? ?? 'en',
      fallbackApplied: json['fallback_applied'] as bool? ?? false,
    );
  }

  final String departmentId;
  final String code;
  final String name;
  final String description;
  final String? contactEmail;
  final String? contactPhone;
  final String? officialWebsite;
  final String? officeAddress;
  final String sourceName;
  final String? sourceUrl;
  final String verificationStatus;
  final String lastReviewedDate;
  final String? reviewDueDate;
  final String selectedLanguage;
  final bool fallbackApplied;
  final bool isOfflineCopy;
  final DateTime? cachedAt;

  Department copyWith({
    bool? isOfflineCopy,
    DateTime? cachedAt,
  }) =>
      Department(
        departmentId: departmentId,
        code: code,
        name: name,
        description: description,
        contactEmail: contactEmail,
        contactPhone: contactPhone,
        officialWebsite: officialWebsite,
        officeAddress: officeAddress,
        sourceName: sourceName,
        sourceUrl: sourceUrl,
        verificationStatus: verificationStatus,
        lastReviewedDate: lastReviewedDate,
        reviewDueDate: reviewDueDate,
        selectedLanguage: selectedLanguage,
        fallbackApplied: fallbackApplied,
        isOfflineCopy: isOfflineCopy ?? this.isOfflineCopy,
        cachedAt: cachedAt ?? this.cachedAt,
      );
}

@immutable
class ServiceSummary {
  const ServiceSummary({
    required this.serviceId,
    required this.departmentId,
    required this.departmentName,
    required this.category,
    required this.title,
    required this.description,
    required this.processingTime,
    required this.isFree,
    required this.isDemo,
    this.applicationMethods = const [],
    required this.sourceName,
    required this.verificationStatus,
    required this.lastReviewedDate,
    this.reviewDueDate,
    required this.selectedLanguage,
    required this.fallbackApplied,
  });

  factory ServiceSummary.fromJson(Map<String, dynamic> json) {
    return ServiceSummary(
      serviceId: json['service_id'] as String? ?? '',
      departmentId: json['department_id'] as String? ?? '',
      departmentName: json['department_name'] as String? ?? '',
      category: json['category'] as String? ?? '',
      title: json['title'] as String? ?? '',
      description: json['description'] as String? ?? '',
      processingTime: json['processing_time'] as String? ?? '',
      isFree: json['is_free'] as bool? ?? false,
      isDemo: json['is_demo'] as bool? ?? true,
      applicationMethods:
          (json['application_methods'] as List<dynamic>? ?? const [])
              .map((e) => e.toString())
              .toList(growable: false),
      sourceName: json['source_name'] as String? ?? '',
      verificationStatus:
          json['verification_status'] as String? ?? 'unverified',
      lastReviewedDate: json['last_reviewed_date'] as String? ?? '',
      reviewDueDate: json['review_due_date'] as String?,
      selectedLanguage: json['selected_language'] as String? ?? 'en',
      fallbackApplied: json['fallback_applied'] as bool? ?? false,
    );
  }

  final String serviceId;
  final String departmentId;
  final String departmentName;
  final String category;
  final String title;
  final String description;
  final String processingTime;
  final bool isFree;
  final bool isDemo;
  final List<String> applicationMethods;
  final String sourceName;
  final String verificationStatus;
  final String lastReviewedDate;
  final String? reviewDueDate;
  final String selectedLanguage;
  final bool fallbackApplied;
}

@immutable
class ServiceListPage {
  const ServiceListPage({
    required this.items,
    required this.total,
    required this.limit,
    required this.offset,
    required this.selectedLanguage,
    required this.fallbackApplied,
    this.isOfflineCopy = false,
    this.cachedAt,
  });

  factory ServiceListPage.fromJson(Map<String, dynamic> json) {
    final items = (json['items'] as List<dynamic>? ?? const [])
        .whereType<Map<String, dynamic>>()
        .map(ServiceSummary.fromJson)
        .toList(growable: false);
    return ServiceListPage(
      items: items,
      total: (json['total'] as num?)?.toInt() ?? items.length,
      limit: (json['limit'] as num?)?.toInt() ?? 20,
      offset: (json['offset'] as num?)?.toInt() ?? 0,
      selectedLanguage: json['selected_language'] as String? ?? 'en',
      fallbackApplied: json['fallback_applied'] as bool? ??
          items.any((item) => item.fallbackApplied),
    );
  }

  final List<ServiceSummary> items;
  final int total;
  final int limit;
  final int offset;
  final String selectedLanguage;
  final bool fallbackApplied;
  final bool isOfflineCopy;
  final DateTime? cachedAt;

  ServiceListPage copyWith({
    List<ServiceSummary>? items,
    int? total,
    bool? isOfflineCopy,
    DateTime? cachedAt,
  }) =>
      ServiceListPage(
        items: items ?? this.items,
        total: total ?? this.total,
        limit: limit,
        offset: offset,
        selectedLanguage: selectedLanguage,
        fallbackApplied: fallbackApplied,
        isOfflineCopy: isOfflineCopy ?? this.isOfflineCopy,
        cachedAt: cachedAt ?? this.cachedAt,
      );
}

@immutable
class DocumentRequirement {
  const DocumentRequirement({
    required this.documentId,
    required this.name,
    this.description,
    required this.isMandatory,
    required this.sampleAvailable,
    this.notes,
  });

  factory DocumentRequirement.fromJson(Map<String, dynamic> json) {
    return DocumentRequirement(
      documentId: json['document_id'] as String? ?? '',
      name: json['name'] as String? ?? '',
      description: json['description'] as String?,
      isMandatory: json['is_mandatory'] as bool? ?? true,
      sampleAvailable: json['sample_available'] as bool? ?? false,
      notes: json['notes'] as String?,
    );
  }

  final String documentId;
  final String name;
  final String? description;
  final bool isMandatory;
  final bool sampleAvailable;
  final String? notes;
}

@immutable
class EligibilityCriterion {
  const EligibilityCriterion({
    required this.criterionId,
    required this.description,
    this.appliesTo,
  });

  factory EligibilityCriterion.fromJson(Map<String, dynamic> json) {
    return EligibilityCriterion(
      criterionId: json['criterion_id'] as String? ?? '',
      description: json['description'] as String? ?? '',
      appliesTo: json['applies_to'] as String?,
    );
  }

  final String criterionId;
  final String description;
  final String? appliesTo;
}

@immutable
class ApplicationStep {
  const ApplicationStep({
    required this.stepNumber,
    required this.title,
    required this.description,
  });

  factory ApplicationStep.fromJson(Map<String, dynamic> json) {
    return ApplicationStep(
      stepNumber: (json['step_number'] as num?)?.toInt() ?? 1,
      title: json['title'] as String? ?? '',
      description: json['description'] as String? ?? '',
    );
  }

  final int stepNumber;
  final String title;
  final String description;
}

@immutable
class FeeItem {
  const FeeItem({
    required this.feeType,
    required this.amountLkr,
    required this.currency,
    this.notes,
  });

  factory FeeItem.fromJson(Map<String, dynamic> json) {
    return FeeItem(
      feeType: json['fee_type'] as String? ?? '',
      amountLkr: (json['amount_lkr'] as num?)?.toDouble() ?? 0.0,
      currency: json['currency'] as String? ?? 'LKR',
      notes: json['notes'] as String?,
    );
  }

  final String feeType;
  final double amountLkr;
  final String currency;
  final String? notes;
}

@immutable
class FeeStructure {
  const FeeStructure({
    required this.isFree,
    this.fees = const [],
    required this.verificationStatus,
    this.paymentMethods = const [],
  });

  factory FeeStructure.fromJson(Map<String, dynamic> json) {
    return FeeStructure(
      isFree: json['is_free'] as bool? ?? false,
      fees: (json['fees'] as List<dynamic>? ?? const [])
          .whereType<Map<String, dynamic>>()
          .map(FeeItem.fromJson)
          .toList(growable: false),
      verificationStatus:
          json['verification_status'] as String? ?? 'unverified',
      paymentMethods: (json['payment_methods'] as List<dynamic>? ?? const [])
          .map((e) => e.toString())
          .toList(growable: false),
    );
  }

  final bool isFree;
  final List<FeeItem> fees;
  final String verificationStatus;
  final List<String> paymentMethods;
}

@immutable
class ServiceDetail {
  const ServiceDetail({
    required this.serviceId,
    required this.departmentId,
    required this.department,
    required this.category,
    required this.title,
    required this.description,
    this.eligibility = const [],
    this.requiredDocuments = const [],
    this.applicationSteps = const [],
    required this.feeStructure,
    required this.processingTime,
    this.applicationMethods = const [],
    this.officialUrl,
    required this.isDemo,
    required this.sourceMetadata,
    required this.selectedLanguage,
    required this.fallbackApplied,
    this.isOfflineCopy = false,
    this.cachedAt,
  });

  factory ServiceDetail.fromJson(Map<String, dynamic> json) {
    return ServiceDetail(
      serviceId: json['service_id'] as String? ?? '',
      departmentId: json['department_id'] as String? ?? '',
      department: Department.fromJson(
        json['department'] as Map<String, dynamic>? ?? const {},
      ),
      category: json['category'] as String? ?? '',
      title: json['title'] as String? ?? '',
      description: json['description'] as String? ?? '',
      eligibility: (json['eligibility'] as List<dynamic>? ?? const [])
          .whereType<Map<String, dynamic>>()
          .map(EligibilityCriterion.fromJson)
          .toList(growable: false),
      requiredDocuments:
          (json['required_documents'] as List<dynamic>? ?? const [])
              .whereType<Map<String, dynamic>>()
              .map(DocumentRequirement.fromJson)
              .toList(growable: false),
      applicationSteps:
          (json['application_steps'] as List<dynamic>? ?? const [])
              .whereType<Map<String, dynamic>>()
              .map(ApplicationStep.fromJson)
              .toList(growable: false),
      feeStructure: FeeStructure.fromJson(
        json['fee_structure'] as Map<String, dynamic>? ?? const {},
      ),
      processingTime: json['processing_time'] as String? ?? '',
      applicationMethods:
          (json['application_methods'] as List<dynamic>? ?? const [])
              .map((e) => e.toString())
              .toList(growable: false),
      officialUrl: json['official_url'] as String?,
      isDemo: json['is_demo'] as bool? ?? true,
      sourceMetadata: SourceMetadata.fromJson(
        json['source_metadata'] as Map<String, dynamic>? ?? const {},
      ),
      selectedLanguage: json['selected_language'] as String? ?? 'en',
      fallbackApplied: json['fallback_applied'] as bool? ?? false,
    );
  }

  final String serviceId;
  final String departmentId;
  final Department department;
  final String category;
  final String title;
  final String description;
  final List<EligibilityCriterion> eligibility;
  final List<DocumentRequirement> requiredDocuments;
  final List<ApplicationStep> applicationSteps;
  final FeeStructure feeStructure;
  final String processingTime;
  final List<String> applicationMethods;
  final String? officialUrl;
  final bool isDemo;
  final SourceMetadata sourceMetadata;
  final String selectedLanguage;
  final bool fallbackApplied;
  final bool isOfflineCopy;
  final DateTime? cachedAt;

  ServiceDetail copyWith({
    bool? isOfflineCopy,
    DateTime? cachedAt,
  }) =>
      ServiceDetail(
        serviceId: serviceId,
        departmentId: departmentId,
        department: department,
        category: category,
        title: title,
        description: description,
        eligibility: eligibility,
        requiredDocuments: requiredDocuments,
        applicationSteps: applicationSteps,
        feeStructure: feeStructure,
        processingTime: processingTime,
        applicationMethods: applicationMethods,
        officialUrl: officialUrl,
        isDemo: isDemo,
        sourceMetadata: sourceMetadata,
        selectedLanguage: selectedLanguage,
        fallbackApplied: fallbackApplied,
        isOfflineCopy: isOfflineCopy ?? this.isOfflineCopy,
        cachedAt: cachedAt ?? this.cachedAt,
      );
}
