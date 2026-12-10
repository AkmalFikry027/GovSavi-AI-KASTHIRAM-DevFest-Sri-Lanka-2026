"""Tests for catalog data models and localization logic."""

from app.modules.catalog.fixtures import get_demo_departments, get_demo_services
from app.modules.catalog.models import (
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
