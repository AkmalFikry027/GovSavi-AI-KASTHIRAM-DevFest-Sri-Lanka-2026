"""Form-validated application draft lifecycle orchestration."""

from datetime import UTC, datetime
from uuid import uuid4

from app.core.exceptions import InvalidRequestError, ResourceNotFoundError
from app.modules.applications.models import (
    ApplicationDraft,
    DraftActivityEvent,
    DraftActivityType,
    DraftStatus,
)
from app.modules.applications.repository import ApplicationDraftRepository
from app.modules.forms.service import FormService
from app.shared.schemas.domain import CitizenID, SupportedLanguage


class ApplicationDraftService:
    def __init__(self, repository: ApplicationDraftRepository, forms: FormService) -> None:
        self._repository = repository
        self._forms = forms

    def create(
        self,
        owner_id: CitizenID,
        template_id: str,
        template_version: int,
        language: SupportedLanguage,
        answers: dict[str, str | int | float | bool | None],
    ) -> ApplicationDraft:
        result = self._forms.validate(template_id, template_version, language, answers)
        self._ensure_storable(result.errors)
        now = datetime.now(UTC)
        draft_id = str(uuid4())
        return self._repository.create(
            ApplicationDraft(
                draft_id=draft_id,
                owner_id=owner_id,
                template_id=template_id,
                template_version=template_version,
                language=language,
                answers=result.normalized_values,
                activity=(
                    DraftActivityEvent(
                        event_id=str(uuid4()),
                        activity_type=DraftActivityType.CREATED,
                        version=1,
                        occurred_at=now,
                    ),
                ),
                created_at=now,
                updated_at=now,
            )
        )

    def get(self, owner_id: CitizenID, draft_id: str) -> ApplicationDraft:
        item = self._repository.get(owner_id, draft_id)
        if item is None:
            raise ResourceNotFoundError()
        return item

    def list(self, owner_id: CitizenID) -> tuple[ApplicationDraft, ...]:
        return self._repository.list(owner_id)

    def update(
        self,
        owner_id: CitizenID,
        draft_id: str,
        *,
        expected_version: int,
        answers: dict[str, str | int | float | bool | None],
        status: DraftStatus | None,
    ) -> ApplicationDraft:
        item = self.get(owner_id, draft_id)
        result = self._forms.validate(
            item.template_id, item.template_version, item.language, answers
        )
        self._ensure_storable(result.errors)
        return self._repository.update(
            owner_id,
            draft_id,
            expected_version=expected_version,
            answers=result.normalized_values,
            status=status.value if status is not None else None,
        )

    def delete(self, owner_id: CitizenID, draft_id: str, *, expected_version: int) -> None:
        self._repository.delete(owner_id, draft_id, expected_version=expected_version)

    @staticmethod
    def _ensure_storable(errors) -> None:
        if any(error.code != "required" for error in errors):
            raise InvalidRequestError()
