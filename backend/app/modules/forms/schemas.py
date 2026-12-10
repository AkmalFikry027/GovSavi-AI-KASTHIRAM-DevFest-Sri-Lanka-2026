"""Request schemas for form discovery and validation."""

import re

from pydantic import Field, field_validator

from app.modules.forms.models import FormScalar
from app.shared.schemas.domain import DomainModel, SupportedLanguage


def validate_answer_map(values: dict[str, FormScalar]) -> dict[str, FormScalar]:
    if any(
        not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", key)
        or (isinstance(value, str) and len(value) > 5000)
        for key, value in values.items()
    ):
        raise ValueError("Form values exceed supported bounds")
    return values


class FormValidationRequest(DomainModel):
    language: SupportedLanguage = SupportedLanguage.ENGLISH
    values: dict[str, FormScalar] = Field(max_length=100, repr=False)

    @field_validator("values")
    @classmethod
    def bound_values(cls, values: dict[str, FormScalar]) -> dict[str, FormScalar]:
        return validate_answer_map(values)
