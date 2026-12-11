"""Journey preview API schemas."""

from typing import Annotated

from pydantic import StringConstraints

from app.shared.schemas.domain import DomainModel, SupportedLanguage


class JourneyPreviewRequest(DomainModel):
    service_id: Annotated[
        str,
        StringConstraints(
            strict=True,
            min_length=1,
            max_length=100,
            pattern=r"^[a-z0-9_-]+$",
        ),
    ]
    language: SupportedLanguage = SupportedLanguage.ENGLISH
