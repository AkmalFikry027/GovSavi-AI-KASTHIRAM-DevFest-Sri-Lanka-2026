"""Stable vocabulary for knowledge publication and source trust decisions."""

from enum import StrEnum

from app.modules.catalog.models import VerificationStatus as SourceClassification

__all__ = [
    "FreshnessStatus",
    "PublicationState",
    "RetrievalMode",
    "SourceClassification",
    "TrustReasonCode",
    "VerificationMethod",
]


class PublicationState(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"
    UNAVAILABLE = "unavailable"


class FreshnessStatus(StrEnum):
    CURRENT = "current"
    OUTDATED = "outdated"
    NOT_YET_EFFECTIVE = "not_yet_effective"
    UNKNOWN = "unknown"


class RetrievalMode(StrEnum):
    FACTUAL = "factual"
    SYNTHETIC_DEMO = "synthetic_demo"


class VerificationMethod(StrEnum):
    HUMAN_OFFICIAL_SOURCE_REVIEW = "human_official_source_review"
    HUMAN_GAZETTE_REVIEW = "human_gazette_review"


class TrustReasonCode(StrEnum):
    ELIGIBLE_FACTUAL = "eligible_factual"
    ELIGIBLE_SYNTHETIC_DEMO = "eligible_synthetic_demo"
    DRAFT = "draft"
    NOT_PUBLISHED = "not_published"
    ARCHIVED = "archived"
    UNAVAILABLE = "unavailable"
    UNSUPPORTED_SCHEMA_VERSION = "unsupported_schema_version"
    SYNTHETIC_NOT_FACTUAL = "synthetic_not_factual"
    UNVERIFIED_SOURCE = "unverified_source"
    WRONG_RETRIEVAL_CLASSIFICATION = "wrong_retrieval_classification"
    INVALID_RECORD = "invalid_record"
    VERIFICATION_EVIDENCE_MISSING = "verification_evidence_missing"
    VERIFICATION_EVIDENCE_MISMATCH = "verification_evidence_mismatch"
    TRUSTED_REVIEW_REGISTRY_REQUIRED = "trusted_review_registry_required"
    UNKNOWN_REVIEWER = "unknown_reviewer"
    UNAUTHORIZED_REVIEWER = "unauthorized_reviewer"
    UNKNOWN_REVIEW_EVIDENCE = "unknown_review_evidence"
    REVIEW_EVIDENCE_REVOKED = "review_evidence_revoked"
    REVIEW_BINDING_MISMATCH = "review_binding_mismatch"
    REVIEW_METADATA_MISSING = "review_metadata_missing"
    NOT_YET_EFFECTIVE = "not_yet_effective"
    REVIEW_DEADLINE_REACHED = "review_deadline_reached"
    SYNTHETIC_CONTEXT_REQUIRED = "synthetic_context_required"
    DEMO_MODE_DISABLED = "demo_mode_disabled"
