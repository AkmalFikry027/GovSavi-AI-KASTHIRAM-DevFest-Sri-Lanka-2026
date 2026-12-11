"""Versioned synthetic dynamic form definitions and localized rendering schemas."""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from app.shared.schemas.domain import DomainModel, PositiveVersion, SupportedLanguage

FormScalar = str | int | float | bool | None
type FormErrorCode = Literal[
    "required", "unknown_field", "invalid_type", "invalid_value", "out_of_range", "hidden_field"
]


class FormFieldType(StrEnum):
    TEXT = "text"
    TEXTAREA = "textarea"
    INTEGER = "integer"
    DECIMAL = "decimal"
    DATE = "date"
    BOOLEAN = "boolean"
    SELECT = "select"


class FormCondition(DomainModel):
    field_id: Annotated[str, StringConstraints(strict=True, pattern=r"^[a-z][a-z0-9_]{0,63}$")]
    operator: Literal["equals", "not_equals"]
    value: FormScalar


class FormOption(DomainModel):
    value: Annotated[str, StringConstraints(strict=True, min_length=1, max_length=64)]
    labels: dict[SupportedLanguage, str]


class FormFieldDefinition(DomainModel):
    field_id: Annotated[str, StringConstraints(strict=True, pattern=r"^[a-z][a-z0-9_]{0,63}$")]
    field_type: FormFieldType
    labels: dict[SupportedLanguage, str]
    help_text: dict[SupportedLanguage, str] = Field(default_factory=dict)
    required: bool = False
    min_length: int | None = Field(default=None, ge=0, le=5000)
    max_length: int | None = Field(default=None, ge=1, le=5000)
    minimum: int | float | None = None
    maximum: int | float | None = None
    options: tuple[FormOption, ...] = ()
    visible_when: FormCondition | None = None

    @model_validator(mode="after")
    def validate_constraints(self) -> "FormFieldDefinition":
        if (
            self.min_length is not None
            and self.max_length is not None
            and self.min_length > self.max_length
        ):
            raise ValueError("min_length cannot exceed max_length")
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ValueError("minimum cannot exceed maximum")
        option_values = [option.value for option in self.options]
        if len(option_values) != len(set(option_values)):
            raise ValueError("Form option values must be unique")
        if self.field_type is FormFieldType.SELECT and not self.options:
            raise ValueError("Select fields require options")
        return self


class FormSection(DomainModel):
    section_id: Annotated[str, StringConstraints(strict=True, pattern=r"^[a-z][a-z0-9_]{0,63}$")]
    order: int = Field(ge=1)
    titles: dict[SupportedLanguage, str]
    field_ids: tuple[str, ...]


class FormTemplate(DomainModel):
    template_id: Annotated[str, StringConstraints(strict=True, pattern=r"^[a-z0-9_-]{1,100}$")]
    version: PositiveVersion
    service_id: Annotated[str, StringConstraints(strict=True, pattern=r"^[a-z0-9_-]{1,100}$")]
    titles: dict[SupportedLanguage, str]
    sections: tuple[FormSection, ...]
    fields: tuple[FormFieldDefinition, ...]
    is_demo: Literal[True] = True
    disclaimers: dict[SupportedLanguage, str] = Field(
        default_factory=lambda: {
            SupportedLanguage.ENGLISH: (
                "Synthetic demonstration form. This is not an official application."
            ),
            SupportedLanguage.SINHALA: "කෘත්‍රිම නිරූපණ පෝරමයකි. මෙය නිල අයදුම්පතක් නොවේ.",
            SupportedLanguage.TAMIL: "செயற்கை விளக்கப் படிவம். இது அதிகாரப்பூர்வ விண்ணப்பம் அல்ல.",
        }
    )

    @model_validator(mode="after")
    def validate_structure(self) -> "FormTemplate":
        field_ids = [field.field_id for field in self.fields]
        section_ids = [section.section_id for section in self.sections]
        section_fields = [field_id for section in self.sections for field_id in section.field_ids]
        if len(field_ids) != len(set(field_ids)) or len(section_ids) != len(set(section_ids)):
            raise ValueError("Form field and section IDs must be unique")
        if set(section_fields) != set(field_ids) or len(section_fields) != len(set(section_fields)):
            raise ValueError("Every form field must appear in exactly one ordered section")
        if sorted(section.order for section in self.sections) != list(
            range(1, len(self.sections) + 1)
        ):
            raise ValueError("Form sections must use contiguous one-based order values")
        field_set = set(field_ids)
        for field in self.fields:
            if field.visible_when is not None and field.visible_when.field_id not in field_set:
                raise ValueError("Conditional fields must reference a field in the template")
            if set(field.labels) != set(SupportedLanguage):
                raise ValueError("Every form field must include all supported languages")
            if any(set(option.labels) != set(SupportedLanguage) for option in field.options):
                raise ValueError("Every form option must include all supported languages")
        if set(self.titles) != set(SupportedLanguage) or set(self.disclaimers) != set(
            SupportedLanguage
        ):
            raise ValueError("Every form template must include all supported languages")
        if any(set(section.titles) != set(SupportedLanguage) for section in self.sections):
            raise ValueError("Every form section must include all supported languages")
        return self


class FormFieldError(DomainModel):
    field_id: str
    code: FormErrorCode


class FormValidationResult(DomainModel):
    valid: bool
    template_id: str
    template_version: int
    selected_language: SupportedLanguage
    fallback_applied: bool
    normalized_values: dict[str, FormScalar] = Field(repr=False)
    errors: tuple[FormFieldError, ...]
