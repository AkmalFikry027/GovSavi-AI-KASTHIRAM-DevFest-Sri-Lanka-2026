"""Synthetic form catalogue and bounded server-side value validation."""

from collections.abc import Mapping
from datetime import date
from math import isfinite
from typing import cast

from app.core.exceptions import ResourceNotFoundError
from app.modules.forms.models import (
    FormCondition,
    FormErrorCode,
    FormFieldDefinition,
    FormFieldError,
    FormFieldType,
    FormOption,
    FormSection,
    FormTemplate,
    FormValidationResult,
)
from app.shared.schemas.domain import SupportedLanguage


def _localized(en: str, si: str, ta: str) -> dict[SupportedLanguage, str]:
    return {
        SupportedLanguage.ENGLISH: en,
        SupportedLanguage.SINHALA: si,
        SupportedLanguage.TAMIL: ta,
    }


_TEMPLATES = (
    FormTemplate(
        template_id="birth_certificate_demo",
        version=1,
        service_id="srv_birth_certificate_copy",
        titles=_localized(
            "Birth certificate copy request (demo)",
            "උප්පැන්න සහතික පිටපත් ඉල්ලීම (නිරූපණය)",
            "பிறப்புச் சான்றிதழ் நகல் கோரிக்கை (விளக்கம்)",
        ),
        sections=(
            FormSection(
                section_id="request",
                order=1,
                titles=_localized("Request", "ඉල්ලීම", "கோரிக்கை"),
                field_ids=("record_year", "delivery_method", "additional_note"),
            ),
        ),
        fields=(
            FormFieldDefinition(
                field_id="record_year",
                field_type=FormFieldType.INTEGER,
                labels=_localized(
                    "Record year (demo value)",
                    "ලියාපදිංචි වර්ෂය (නිරූපණ අගය)",
                    "பதிவு ஆண்டு (விளக்க மதிப்பு)",
                ),
                required=True,
                minimum=1800,
                maximum=2100,
            ),
            FormFieldDefinition(
                field_id="delivery_method",
                field_type=FormFieldType.SELECT,
                labels=_localized("Preferred handling", "කැමති ක්‍රමය", "விருப்பமான முறை"),
                required=True,
                options=(
                    FormOption(
                        value="collection", labels=_localized("Collection", "ලබා ගැනීම", "பெறுதல்")
                    ),
                    FormOption(value="postal", labels=_localized("Postal", "තැපැල්", "அஞ்சல்")),
                ),
            ),
            FormFieldDefinition(
                field_id="additional_note",
                field_type=FormFieldType.TEXTAREA,
                labels=_localized("Optional demo note", "විකල්ප නිරූපණ සටහන", "விருப்ப விளக்கக் குறிப்பு"),
                required=False,
                max_length=500,
            ),
        ),
    ),
    FormTemplate(
        template_id="passport_demo",
        version=1,
        service_id="srv_passport_ordinary",
        titles=_localized(
            "Passport preparation form (demo)",
            "විදේශ ගමන් බලපත්‍ර සූදානම් කිරීමේ පෝරමය (නිරූපණය)",
            "கடவுச்சீட்டு தயாரிப்பு படிவம் (விளக்கம்)",
        ),
        sections=(
            FormSection(
                section_id="preparation",
                order=1,
                titles=_localized("Preparation", "සූදානම", "தயாரிப்பு"),
                field_ids=(
                    "application_type",
                    "urgent_service",
                    "urgent_reason",
                    "additional_note",
                ),
            ),
        ),
        fields=(
            FormFieldDefinition(
                field_id="application_type",
                field_type=FormFieldType.SELECT,
                labels=_localized("Application type", "අයදුම් වර්ගය", "விண்ணப்ப வகை"),
                required=True,
                options=(
                    FormOption(
                        value="first",
                        labels=_localized("First application", "පළමු අයදුම", "முதல் விண்ணப்பம்"),
                    ),
                    FormOption(
                        value="renewal", labels=_localized("Renewal", "අලුත් කිරීම", "புதுப்பித்தல்")
                    ),
                ),
            ),
            FormFieldDefinition(
                field_id="urgent_service",
                field_type=FormFieldType.BOOLEAN,
                labels=_localized(
                    "Request urgent service (demo)",
                    "කඩිනම් සේවාව ඉල්ලීම (නිරූපණය)",
                    "அவசர சேவையை கோருதல் (விளக்கம்)",
                ),
                required=True,
            ),
            FormFieldDefinition(
                field_id="urgent_reason",
                field_type=FormFieldType.TEXT,
                labels=_localized("Optional demo reason", "විකල්ප නිරූපණ හේතුව", "விருப்ப விளக்கக் காரணம்"),
                max_length=160,
                visible_when=FormCondition(
                    field_id="urgent_service", operator="equals", value=True
                ),
            ),
            FormFieldDefinition(
                field_id="additional_note",
                field_type=FormFieldType.TEXTAREA,
                labels=_localized("Optional demo note", "විකල්ප නිරූපණ සටහන", "விருப்ப விளக்கக் குறிப்பு"),
                max_length=500,
            ),
        ),
    ),
    FormTemplate(
        template_id="pension_demo",
        version=1,
        service_id="srv_senior_pension",
        titles=_localized(
            "Pension planning form (demo)",
            "විශ්‍රාම වැටුප් සැලසුම් පෝරමය (නිරූපණය)",
            "ஓய்வூதிய திட்டமிடல் படிவம் (விளக்கம்)",
        ),
        sections=(
            FormSection(
                section_id="planning",
                order=1,
                titles=_localized("Planning", "සැලසුම් කිරීම", "திட்டமிடல்"),
                field_ids=("expected_retirement_year", "has_current_checklist", "additional_note"),
            ),
        ),
        fields=(
            FormFieldDefinition(
                field_id="expected_retirement_year",
                field_type=FormFieldType.INTEGER,
                labels=_localized(
                    "Expected retirement year (demo value)",
                    "අපේක්ෂිත විශ්‍රාම වර්ෂය (නිරූපණ අගය)",
                    "எதிர்பார்க்கப்படும் ஓய்வு ஆண்டு (விளக்க மதிப்பு)",
                ),
                required=True,
                minimum=1900,
                maximum=2200,
            ),
            FormFieldDefinition(
                field_id="has_current_checklist",
                field_type=FormFieldType.BOOLEAN,
                labels=_localized(
                    "Have you checked the current official checklist?",
                    "වර්තමාන නිල ලේඛන ලැයිස්තුව පරීක්ෂා කළාද?",
                    "தற்போதைய அதிகாரப்பூர்வ பட்டியலைச் சரிபார்த்தீர்களா?",
                ),
                required=True,
            ),
            FormFieldDefinition(
                field_id="additional_note",
                field_type=FormFieldType.TEXTAREA,
                labels=_localized("Optional demo note", "විකල්ප නිරූපණ සටහන", "விருப்ப விளக்கக் குறிப்பு"),
                max_length=500,
            ),
        ),
    ),
)


class FormService:
    def __init__(self) -> None:
        self._templates = {template.template_id: template for template in _TEMPLATES}

    def list_templates(self, service_id: str | None = None) -> tuple[FormTemplate, ...]:
        return tuple(
            template
            for template in sorted(self._templates.values(), key=lambda item: item.template_id)
            if service_id is None or template.service_id == service_id
        )

    def get_template(self, template_id: str, version: int) -> FormTemplate:
        template = self._templates.get(template_id)
        if template is None or template.version != version:
            raise ResourceNotFoundError()
        return template

    def validate(
        self,
        template_id: str,
        version: int,
        language: SupportedLanguage,
        values: Mapping[str, object],
    ) -> FormValidationResult:
        template = self.get_template(template_id, version)
        definitions = {field.field_id: field for field in template.fields}
        errors: list[FormFieldError] = [
            FormFieldError(field_id=key, code="unknown_field")
            for key in sorted(set(values) - set(definitions))
        ]
        normalized: dict[str, str | int | float | bool | None] = {}
        for field in template.fields:
            value = values.get(field.field_id)
            if not _visible(field, values):
                if field.field_id in values:
                    errors.append(FormFieldError(field_id=field.field_id, code="hidden_field"))
                continue
            if value is None or value == "":
                if field.required:
                    errors.append(FormFieldError(field_id=field.field_id, code="required"))
                elif field.field_id in values:
                    normalized[field.field_id] = None
                continue
            error = _validate_value(field, value)
            if error is not None:
                errors.append(FormFieldError(field_id=field.field_id, code=error))
            else:
                normalized[field.field_id] = value  # type: ignore[assignment]
        return FormValidationResult(
            valid=not errors,
            template_id=template.template_id,
            template_version=template.version,
            selected_language=language,
            fallback_applied=False,
            normalized_values=normalized,
            errors=tuple(errors),
        )


def _visible(field: FormFieldDefinition, values: Mapping[str, object]) -> bool:
    condition = field.visible_when
    if condition is None:
        return True
    actual = values.get(condition.field_id)
    return (actual == condition.value) == (condition.operator == "equals")


def _validate_value(field: FormFieldDefinition, value: object) -> FormErrorCode | None:
    kind = field.field_type
    if kind in {FormFieldType.TEXT, FormFieldType.TEXTAREA}:
        if not isinstance(value, str):
            return "invalid_type"
        if field.min_length is not None and len(value) < field.min_length:
            return "out_of_range"
        if field.max_length is not None and len(value) > field.max_length:
            return "out_of_range"
        return None
    if kind is FormFieldType.INTEGER:
        if type(value) is not int:
            return "invalid_type"
        number: int | float = value
    elif kind is FormFieldType.DECIMAL:
        if type(value) not in {int, float}:
            return "invalid_type"
        number = float(cast(int | float, value))
        if not isfinite(number):
            return "invalid_value"
    elif kind is FormFieldType.BOOLEAN:
        return None if type(value) is bool else "invalid_type"
    elif kind is FormFieldType.DATE:
        if not isinstance(value, str):
            return "invalid_type"
        try:
            date.fromisoformat(value)
        except ValueError:
            return "invalid_value"
        return None
    elif kind is FormFieldType.SELECT:
        if not isinstance(value, str):
            return "invalid_type"
        return None if value in {option.value for option in field.options} else "invalid_value"
    else:
        return "invalid_type"
    if field.minimum is not None and number < field.minimum:
        return "out_of_range"
    if field.maximum is not None and number > field.maximum:
        return "out_of_range"
    return None
