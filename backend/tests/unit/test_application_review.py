from uuid import uuid4

import pytest

from app.core.exceptions import InvalidRequestError, ResourceConflictError
from app.modules.applications.models import DraftStatus
from app.modules.applications.repository import InMemoryApplicationDraftRepository
from app.modules.applications.review import (
    ApplicationReviewService,
    ReviewConfirmationRequest,
)
from app.modules.applications.service import ApplicationDraftService
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.catalog.service import CatalogService
from app.modules.documents.models import DocumentChecklistStatus
from app.modules.documents.service import DocumentAssistanceService
from app.modules.forms.service import FormService
from app.shared.schemas.domain import SupportedLanguage


def _services():
    repository = InMemoryApplicationDraftRepository()
    forms = FormService()
    drafts = ApplicationDraftService(repository, forms)
    documents = DocumentAssistanceService(
        drafts,
        repository,
        forms,
        CatalogService(InMemoryCatalogRepository()),
    )
    review = ApplicationReviewService(drafts, repository, forms, documents)
    return repository, drafts, documents, review


@pytest.mark.asyncio
async def test_review_reports_missing_fields_and_required_documents():
    _, drafts, _, review = _services()
    owner = uuid4()
    draft = drafts.create(owner, "passport_demo", 1, SupportedLanguage.ENGLISH, {})

    _, summary = await review.get_summary(owner, draft.draft_id)

    assert summary.is_complete is False
    assert set(summary.missing_field_ids) == {"application_type", "urgent_service"}
    assert summary.missing_document_ids
    assert summary.can_confirm is False
    with pytest.raises(InvalidRequestError):
        await review.confirm(
            owner,
            draft.draft_id,
            ReviewConfirmationRequest(expected_version=draft.version, citizen_confirmed=True),
        )


@pytest.mark.asyncio
async def test_review_confirmation_binds_version_and_is_invalidated_by_draft_change():
    _, drafts, documents, review = _services()
    owner = uuid4()
    draft = drafts.create(owner, "passport_demo", 1, SupportedLanguage.ENGLISH, {})
    draft = drafts.update(
        owner,
        draft.draft_id,
        expected_version=draft.version,
        answers={"application_type": "first", "urgent_service": True},
        status=DraftStatus.IN_PROGRESS,
    )
    checklist = await documents.get_checklist(owner, draft.draft_id)
    for item in checklist.items:
        draft = await documents.update_status(
            owner,
            draft.draft_id,
            item.document_id,
            expected_version=draft.version,
            status=DocumentChecklistStatus.CHECKED,
        )

    _, summary = await review.get_summary(owner, draft.draft_id)
    assert summary.is_complete is True
    assert summary.can_confirm is True
    confirmation = await review.confirm(
        owner,
        draft.draft_id,
        ReviewConfirmationRequest(expected_version=draft.version, citizen_confirmed=True),
    )
    confirmed_draft = drafts.get(owner, draft.draft_id)
    assert confirmation.draft_version == confirmed_draft.version
    assert confirmed_draft.review_confirmation is not None
    assert confirmed_draft.review_confirmation.confirmed_version == confirmed_draft.version

    with pytest.raises(ResourceConflictError):
        await review.confirm(
            owner,
            draft.draft_id,
            ReviewConfirmationRequest(expected_version=draft.version, citizen_confirmed=True),
        )
    confirmed_checklist = await documents.get_checklist(owner, draft.draft_id)
    document_id = confirmed_checklist.items[0].document_id
    changed_document = await documents.update_status(
        owner,
        draft.draft_id,
        document_id,
        expected_version=confirmed_draft.version,
        status=DocumentChecklistStatus.PREPARED,
    )
    assert changed_document.review_confirmation is None
    changed_document = await documents.update_status(
        owner,
        draft.draft_id,
        document_id,
        expected_version=changed_document.version,
        status=DocumentChecklistStatus.CHECKED,
    )
    updated = drafts.update(
        owner,
        draft.draft_id,
        expected_version=changed_document.version,
        answers={"application_type": "first", "urgent_service": True, "additional_note": "Demo"},
        status=DraftStatus.IN_PROGRESS,
    )
    assert updated.review_confirmation is None
    _, after_edit = await review.get_summary(owner, draft.draft_id)
    assert after_edit.is_complete is True
    assert after_edit.confirmation_valid is False
