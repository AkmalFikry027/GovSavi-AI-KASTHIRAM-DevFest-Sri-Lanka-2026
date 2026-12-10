"""Unit tests for explicit simulated submission and receipt tracking."""

from uuid import uuid4

import pytest

from app.core.exceptions import InvalidRequestError, ResourceConflictError, ResourceNotFoundError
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
from app.modules.submission.models import (
    SimulatedSubmissionRequest,
    SubmissionCancellationRequest,
)
from app.modules.submission.service import SimulatedSubmissionService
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
    reviews = ApplicationReviewService(drafts, repository, forms, documents)
    submissions = SimulatedSubmissionService(repository, reviews, forms)
    return repository, drafts, documents, reviews, submissions


async def _ready_application(owner_id):
    repository, drafts, documents, reviews, submissions = _services()
    draft = drafts.create(
        owner_id,
        "passport_demo",
        1,
        SupportedLanguage.ENGLISH,
        {},
    )
    draft = drafts.update(
        owner_id,
        draft.draft_id,
        expected_version=draft.version,
        answers={"application_type": "first", "urgent_service": False},
        status=DraftStatus.IN_PROGRESS,
    )
    checklist = await documents.get_checklist(owner_id, draft.draft_id)
    for item in checklist.items:
        draft = await documents.update_status(
            owner_id,
            draft.draft_id,
            item.document_id,
            expected_version=draft.version,
            status=DocumentChecklistStatus.CHECKED,
        )
    confirmed = await reviews.confirm(
        owner_id,
        draft.draft_id,
        ReviewConfirmationRequest(expected_version=draft.version, citizen_confirmed=True),
    )
    return repository, drafts, submissions, draft.draft_id, confirmed.draft_version


@pytest.mark.asyncio
async def test_submission_requires_complete_currently_confirmed_application():
    _, drafts, _, _, submissions = _services()
    owner_id = uuid4()
    draft = drafts.create(
        owner_id,
        "passport_demo",
        1,
        SupportedLanguage.ENGLISH,
        {},
    )

    with pytest.raises(InvalidRequestError):
        await submissions.submit(
            owner_id,
            draft.draft_id,
            SimulatedSubmissionRequest(
                expected_version=draft.version,
                idempotency_key="demo-submission-key-0001",
            ),
        )


@pytest.mark.asyncio
async def test_submission_is_idempotent_and_receipt_is_owner_scoped():
    owner_id = uuid4()
    repository, _, submissions, draft_id, version = await _ready_application(owner_id)
    request = SimulatedSubmissionRequest(
        expected_version=version,
        idempotency_key="demo-submission-key-0002",
    )

    first = await submissions.submit(owner_id, draft_id, request)
    replay = await submissions.submit(owner_id, draft_id, request)

    assert first.receipt == replay.receipt
    assert first.receipt.is_simulated is True
    assert first.receipt.real_submission_succeeded is False
    assert "NOT AN OFFICIAL" in first.receipt.label
    assert len(repository.list_submissions(owner_id)) == 1
    with pytest.raises(ResourceConflictError):
        await submissions.submit(
            owner_id,
            draft_id,
            SimulatedSubmissionRequest(
                expected_version=version,
                idempotency_key="demo-submission-key-0003",
            ),
        )
    with pytest.raises(ResourceNotFoundError):
        submissions.get(uuid4(), draft_id)


@pytest.mark.asyncio
async def test_tracking_returns_receipt_and_only_permits_single_cancellation():
    owner_id = uuid4()
    repository, drafts, submissions, draft_id, version = await _ready_application(owner_id)
    submitted = await submissions.submit(
        owner_id,
        draft_id,
        SimulatedSubmissionRequest(
            expected_version=version,
            idempotency_key="demo-submission-key-0004",
        ),
    )

    assert submissions.get(owner_id, draft_id).receipt == submitted.receipt
    assert [item.receipt.draft_id for item in submissions.list(owner_id)] == [draft_id]
    with pytest.raises(InvalidRequestError):
        drafts.update(
            owner_id,
            draft_id,
            expected_version=version + 1,
            answers={"application_type": "renewal", "urgent_service": False},
            status=None,
        )
    with pytest.raises(InvalidRequestError):
        repository.update_document_progress(
            owner_id,
            draft_id,
            expected_version=version + 1,
            document_progress=(),
        )
    cancelled = submissions.cancel(
        owner_id,
        draft_id,
        SubmissionCancellationRequest(expected_version=version),
    )

    assert cancelled.receipt.status.value == "demo_cancelled"
    with pytest.raises(InvalidRequestError):
        submissions.cancel(
            owner_id,
            draft_id,
            SubmissionCancellationRequest(expected_version=version),
        )
