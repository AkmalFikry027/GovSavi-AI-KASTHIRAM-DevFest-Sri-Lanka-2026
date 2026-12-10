"""Tests for the citizen-owned demonstration wallet projection."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.core.exceptions import ResourceConflictError, ResourceNotFoundError
from app.modules.applications.repository import InMemoryApplicationDraftRepository
from app.modules.applications.service import ApplicationDraftService
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.catalog.service import CatalogService
from app.modules.documents.service import DocumentAssistanceService
from app.modules.forms.service import FormService
from app.modules.identity.models import IdentityAssurance
from app.modules.identity.wallet import DemonstrationWalletService
from app.shared.schemas.domain import SupportedLanguage


@pytest.mark.asyncio
async def test_wallet_lists_and_removes_only_owned_synthetic_document_references():
    owner = uuid4()
    repository = InMemoryApplicationDraftRepository()
    forms = FormService()
    drafts = ApplicationDraftService(repository, forms)
    documents = DocumentAssistanceService(
        drafts,
        repository,
        forms,
        CatalogService(InMemoryCatalogRepository()),
    )
    wallet = DemonstrationWalletService(repository, forms)
    draft = drafts.create(owner, "passport_demo", 1, SupportedLanguage.ENGLISH, {})
    checklist = await documents.get_checklist(owner, draft.draft_id)
    item = checklist.items[0]
    sample = await documents.add_synthetic_sample(
        owner,
        draft.draft_id,
        item.document_id,
        expected_version=draft.version,
    )
    reference = sample.document.reference
    assert reference is not None

    assurance = IdentityAssurance.simulated(
        citizen_id=owner,
        attempt_id=uuid4(),
        at=datetime.now(UTC),
    )
    response = wallet.get(owner, assurance, SupportedLanguage.ENGLISH)

    assert response.is_demo is True
    assert "NOT AN OFFICIAL DIGITAL IDENTITY" in response.label
    assert response.assurance.is_current_synthetic is True
    assert len(response.documents) == 1
    assert response.documents[0].reference_id == reference.reference_id
    assert response.documents[0].expires_at is not None
    assert response.documents[0].is_expired is False
    assert not hasattr(response.documents[0], "sample_extraction")

    with pytest.raises(ResourceConflictError):
        wallet.remove_document_reference(
            owner,
            draft.draft_id,
            item.document_id,
            reference.reference_id,
            expected_version=sample.draft_version - 1,
        )
    removed = wallet.remove_document_reference(
        owner,
        draft.draft_id,
        item.document_id,
        reference.reference_id,
        expected_version=sample.draft_version,
    )
    assert removed.version == sample.draft_version + 1
    assert wallet.get(owner, assurance, SupportedLanguage.ENGLISH).documents == ()

    with pytest.raises(ResourceNotFoundError):
        wallet.remove_document_reference(
            uuid4(),
            draft.draft_id,
            item.document_id,
            reference.reference_id,
            expected_version=removed.version,
        )
    with pytest.raises(ResourceNotFoundError):
        wallet.remove_document_reference(
            owner,
            draft.draft_id,
            item.document_id,
            reference.reference_id,
            expected_version=sample.draft_version,
        )
