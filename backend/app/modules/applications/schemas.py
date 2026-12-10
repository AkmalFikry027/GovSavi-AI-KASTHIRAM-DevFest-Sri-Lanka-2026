"""Application draft request contracts."""

from datetime import datetime
from typing import Annotated

from pydantic import Field, StringConstraints, field_validator

from app.modules.applications.models import DraftUpdate
from app.modules.forms.models import FormScalar
from app.modules.forms.schemas import validate_answer_map
from app.shared.schemas.domain import DomainModel, PositiveVersion, SupportedLanguage


class DraftCreateRequest(DomainModel):
    template_id: Annotated[
        str, StringConstraints(strict=True, min_length=1, max_length=100, pattern=r"^[a-z0-9_-]+$")
    ]
    template_version: PositiveVersion
    language: SupportedLanguage = SupportedLanguage.ENGLISH
    answers: dict[str, FormScalar] = Field(default_factory=dict, max_length=100, repr=False)

    @field_validator("answers")
    @classmethod
    def bound_answers(cls, values: dict[str, FormScalar]) -> dict[str, FormScalar]:
        return validate_answer_map(values)


class DraftUpdateRequest(DraftUpdate):
    @field_validator("answers")
    @classmethod
    def bound_answers(cls, values: dict[str, FormScalar]) -> dict[str, FormScalar]:
        return validate_answer_map(values)


class DraftDeleteRequest(DomainModel):
    expected_version: PositiveVersion


class DraftSyncResponse(DomainModel):
    """Acknowledgement for an online synchronization of a locally edited draft."""

    status: str = "synced"
    draft_id: str
    version: PositiveVersion
    updated_at: datetime
