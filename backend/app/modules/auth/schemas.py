"""Strict public request DTOs for self-service authentication operations."""

from typing import Literal

from app.shared.schemas.domain import DomainModel


class SessionRevocationRequest(DomainModel):
    confirm_all_sessions: Literal[True]
