import pytest

from app.core.exceptions import ResourceNotFoundError
from app.modules.forms.service import FormService
from app.shared.schemas.domain import SupportedLanguage


def test_templates_are_versioned_localized_and_cover_three_demo_journeys() -> None:
    service = FormService()
    templates = service.list_templates()

    assert {template.service_id for template in templates} == {
        "srv_birth_certificate_copy",
        "srv_passport_ordinary",
        "srv_senior_pension",
    }
    assert all(template.version == 1 and template.is_demo for template in templates)
    assert all(
        set(template.titles) == set(SupportedLanguage)
        and all(set(field.labels) == set(SupportedLanguage) for field in template.fields)
        for template in templates
    )


def test_server_validation_returns_normalized_values_and_required_errors() -> None:
    result = FormService().validate(
        "passport_demo",
        1,
        SupportedLanguage.TAMIL,
        {"application_type": "first", "urgent_service": True},
    )

    assert result.valid is True
    assert result.normalized_values == {
        "application_type": "first",
        "urgent_service": True,
    }
    assert result.selected_language is SupportedLanguage.TAMIL
    assert result.errors == ()

    incomplete = FormService().validate(
        "passport_demo", 1, SupportedLanguage.ENGLISH, {"application_type": "other"}
    )
    assert incomplete.valid is False
    assert {error.code for error in incomplete.errors} == {"invalid_value", "required"}


def test_unknown_template_version_and_fields_are_rejected() -> None:
    service = FormService()
    with pytest.raises(ResourceNotFoundError):
        service.get_template("passport_demo", 99)

    result = service.validate(
        "birth_certificate_demo",
        1,
        SupportedLanguage.ENGLISH,
        {"record_year": 1700, "delivery_method": "collection", "unexpected": "value"},
    )
    assert result.valid is False
    assert {(error.field_id, error.code) for error in result.errors} == {
        ("record_year", "out_of_range"),
        ("unexpected", "unknown_field"),
    }


def test_conditional_field_visibility_is_validated_server_side() -> None:
    service = FormService()
    visible = service.validate(
        "passport_demo",
        1,
        SupportedLanguage.ENGLISH,
        {"application_type": "first", "urgent_service": True, "urgent_reason": "Demo"},
    )
    hidden = service.validate(
        "passport_demo",
        1,
        SupportedLanguage.ENGLISH,
        {"application_type": "first", "urgent_service": False, "urgent_reason": "Demo"},
    )

    assert visible.valid is True
    assert any(
        error.field_id == "urgent_reason" and error.code == "hidden_field"
        for error in hidden.errors
    )
