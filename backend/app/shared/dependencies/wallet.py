"""Demonstration wallet dependency wiring."""

from typing import Annotated

from fastapi import Depends

from app.modules.applications.repository import ApplicationDraftRepository
from app.modules.forms.service import FormService
from app.modules.identity.wallet import DemonstrationWalletService
from app.shared.dependencies.applications import get_application_draft_repository


def get_demonstration_wallet_service(
    repository: Annotated[
        ApplicationDraftRepository,
        Depends(get_application_draft_repository),
    ],
) -> DemonstrationWalletService:
    return DemonstrationWalletService(repository, FormService())
