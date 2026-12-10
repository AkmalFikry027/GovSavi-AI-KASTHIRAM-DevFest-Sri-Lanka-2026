"""Minimal verified Firebase subject, independent of GovSavi account authorization."""

from typing import Literal, Self

from pydantic import Field, model_validator

from app.shared.schemas.domain import DomainModel, FirebaseUID, UTCTimestamp


class AuthenticatedPrincipal(DomainModel):
    firebase_uid: FirebaseUID = Field(repr=False)
    issued_at: UTCTimestamp
    expires_at: UTCTimestamp
    auth_time: UTCTimestamp
    sign_in_provider: Literal["password"]

    @model_validator(mode="after")
    def validate_times(self) -> Self:
        if not self.auth_time <= self.issued_at < self.expires_at:
            raise ValueError("Inconsistent authentication timestamps")
        return self
