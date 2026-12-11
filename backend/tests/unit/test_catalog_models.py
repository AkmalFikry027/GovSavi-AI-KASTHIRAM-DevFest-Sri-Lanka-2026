"""Tests for catalog data models and localization logic."""

import pytest
from pydantic import ValidationError

from app.modules.catalog.fixtures import get_demo_departments, get_demo_services
from app.modules.catalog.models import (
    Department,
    GovernmentService,
    MultilingualText,
    ServiceCategory,
    VerificationStatus,
)
from app.shared.schemas.domain import SupportedLanguage


def test_multilingual_text_localization():
    text = MultilingualText(en="Passport Service", si="විදේශ ගමන් බලපත්‍ර සේවාව", ta="கடவுச்சீட்டு சேவை")
    val_en, fb_en = text.localize(SupportedLanguage.ENGLISH)
    assert val_en == "Passport Service"
    assert not fb_en

    val_si, fb_si = text.localize(SupportedLanguage.SINHALA)
    assert val_si == "විදේශ ගමන් බලපත්‍ර සේවාව"
    assert not fb_si

    val_ta, fb_ta = text.localize(SupportedLanguage.TAMIL)
    assert val_ta == "கடவுச்சீட்டு சேவை"
    assert not fb_ta


def test_multilingual_text_fallback():
    # Only English provided
    text = MultilingualText(en="English Only Title")
    val_si, fb_si = text.localize(SupportedLanguage.SINHALA)
    assert val_si == "English Only Title"
    assert fb_si  # Fallback was applied

    val_ta, fb_ta = text.localize(SupportedLanguage.TAMIL)
    assert val_ta == "English Only Title"
    assert fb_ta


def test_demo_fixtures_structure():
    departments = get_demo_departments()
    services = get_demo_services()

    assert len(departments) == 5
    assert len(services) == 6

    dept_ids = {d.department_id for d in departments}
    for srv in services:
        assert srv.department_id in dept_ids
        assert srv.is_demo is True
        assert srv.source_metadata.verification_status in [
            VerificationStatus.VERIFIED_OFFICIAL,
            VerificationStatus.SYNTHETIC_DEMO,
            VerificationStatus.UNVERIFIED,
        ]
        if srv.source_metadata.verification_status is VerificationStatus.VERIFIED_OFFICIAL:
            assert srv.source_metadata.source_references
            assert srv.source_metadata.review_due_date is not None


def test_service_model_validation():
    srv = GovernmentService(
        service_id="srv_test_01",
        department_id="dept_test",
        title=MultilingualText(en="Test Service"),
        description=MultilingualText(en="Test Description"),
        category=ServiceCategory.IDENTITY_AND_TRAVEL,
        fee_structure={"is_free": True},
        processing_time=MultilingualText(en="5 days"),
        source_metadata={
            "source_name": "Test Source",
            "source_url": "https://gov.example.lk",
            "last_reviewed_date": "2026-01-01",
            "disclaimer": "DEMO ONLY — NOT AN OFFICIAL GOVERNMENT SERVICE",
            "verification_status": "unverified",
        },
    )
    assert srv.service_id == "srv_test_01"
    assert srv.is_published is True
    assert srv.is_demo is True


def test_service_search_keywords_include_localized_titles_and_descriptions():
    service = next(
        item for item in get_demo_services() if item.service_id == "srv_birth_certificate_copy"
    )

    assert "birth" in service.search_keywords
    assert "birth certificate" in service.search_keywords
    assert "උප්පැන්න" in service.search_keywords
    assert "கடவுச்சீட்டு" not in service.search_keywords


def test_verified_official_service_requires_source_references():
    with pytest.raises(ValidationError, match="must include source references"):
        GovernmentService(
            service_id="srv_missing_provenance",
            department_id="dept_test",
            category=ServiceCategory.IDENTITY_AND_TRAVEL,
            title={"en": "Test Service"},
            description={"en": "Test description"},
            fee_structure={"is_free": False},
            processing_time={"en": "Unknown"},
            source_metadata={
                "source_name": "Official source",
                "source_url": "https://example.gov.lk",
                "last_reviewed_date": "2026-12-10",
                "verification_status": "verified_official",
            },
        )


def test_verified_official_department_requires_source_references():
    with pytest.raises(ValidationError, match="must include source references"):
        Department(
            department_id="dept_missing_provenance",
            code="DMP",
            name={"en": "Test Department"},
            description={"en": "Test department description"},
            source_metadata={
                "source_name": "Official source",
                "last_reviewed_date": "2026-12-10",
                "verification_status": "verified_official",
            },
        )


def test_source_dates_must_be_valid_calendar_dates():
    with pytest.raises(ValidationError, match="valid ISO 8601 calendar date"):
        GovernmentService(
            service_id="srv_invalid_date",
            department_id="dept_test",
            category=ServiceCategory.IDENTITY_AND_TRAVEL,
            title={"en": "Test Service"},
            description={"en": "Test description"},
            fee_structure={"is_free": False},
            processing_time={"en": "Unknown"},
            source_metadata={
                "source_name": "Test source",
                "last_reviewed_date": "2026-13-40",
            },
        )
