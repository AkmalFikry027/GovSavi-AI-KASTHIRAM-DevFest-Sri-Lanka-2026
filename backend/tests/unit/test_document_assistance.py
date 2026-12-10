from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core.exceptions import ResourceNotFoundError
from app.modules.applications.repository import InMemoryApplicationDraftRepository
from app.modules.applications.service import ApplicationDraftService
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.catalog.service import CatalogService
from app.modules.documents.models import DocumentChecklistStatus, SyntheticCorrectionRequest
from app.modules.documents.service import DocumentAssistanceService
from app.modules.forms.service import FormService
from app.shared.schemas.domain import SupportedLanguage


def _service():
    repository = InMemoryApplicationDraftRepository()
    forms = FormService()
    drafts = ApplicationDraftService(repository, forms)
    catalogue = CatalogService(InMemoryCatalogRepository())
    return repository, drafts, DocumentAssistanceService(drafts, repository, forms, catalogue)


@pytest.mark.asyncio
async def test_catalogue_checklist_uses_source_requirements_and_detects_missing_items():
    _, drafts, documents = _service()
    owner = uuid4()
    draft = drafts.create(owner, "passport_demo", 1, SupportedLanguage.ENGLISH, {})

    checklist = await documents.get_checklist(owner, draft.draft_id)

    assert checklist.catalogue_record_version >= 1
    assert checklist.source_name
    assert checklist.items
    assert checklist.missing_required_document_ids == tuple(
        item.document_id for item in checklist.items if item.is_mandatory
    )
    assert "upload" in checklist.disclaimer.lower()


@pytest.mark.asyncio
async def test_synthetic_sample_and_manual_correction_never_mark_document_present():
    _, drafts, documents = _service()
    owner = uuid4()
    draft = drafts.create(owner, "passport_demo", 1, SupportedLanguage.ENGLISH, {})
    checklist = await documents.get_checklist(owner, draft.draft_id)
    item = checklist.items[0]

    sample = await documents.add_synthetic_sample(
        owner, draft.draft_id, item.document_id, expected_version=draft.version
    )
    reference = sample.document.reference
    assert reference is not None and reference.is_synthetic is True
    assert sample.document.sample_extraction is not None
    assert sample.document.sample_extraction.fields["sample_code"] == "DEMO-0000"

    corrected = await documents.correct_synthetic_sample(
        owner,
        draft.draft_id,
        item.document_id,
        SyntheticCorrectionRequest(
            expected_version=sample.draft_version,
            reference_id=reference.reference_id,
            corrections={"sample_code": "DEMO-0001"},
        ),
    )
    updated_checklist = await documents.get_checklist(owner, draft.draft_id)
    updated_item = next(
        row for row in updated_checklist.items if row.document_id == item.document_id
    )
    assert corrected.version == sample.draft_version + 1
    assert updated_item.sample_extraction is not None
    assert updated_item.sample_extraction.fields["sample_code"] == "DEMO-0001"
    assert updated_item.status.value == "missing"
    assert item.document_id in updated_checklist.missing_required_document_ids


@pytest.mark.asyncio
async def test_document_status_and_unknown_document_are_owner_scoped():
    _, drafts, documents = _service()
    owner = uuid4()
    draft = drafts.create(owner, "passport_demo", 1, SupportedLanguage.TAMIL, {})

    with pytest.raises(ResourceNotFoundError):
        await documents.update_status(
            uuid4(),
            draft.draft_id,
            "unlisted_document",
            expected_version=1,
            status=DocumentChecklistStatus.CHECKED,
        )

    item = (await documents.get_checklist(owner, draft.draft_id)).items[0]
    updated = await documents.update_status(
        owner,
        draft.draft_id,
        item.document_id,
        expected_version=1,
        status=DocumentChecklistStatus.CHECKED,
    )
    assert updated.version == 2
    checklist = await documents.get_checklist(owner, draft.draft_id)
    assert checklist.items[0].status.value == "checked"


def test_correction_schema_only_accepts_synthetic_sample_fields():
    with pytest.raises(ValidationError):
        SyntheticCorrectionRequest(
            expected_version=1,
            reference_id=f"demo-{'a' * 32}",
            corrections={"private_value": "synthetic"},
        )
