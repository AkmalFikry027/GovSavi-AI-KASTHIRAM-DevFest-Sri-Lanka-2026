from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.security.authorization import AuthorizationActorType, AuthorizationContext
from app.main import app
from app.modules.applications.models import DraftStatus
from app.modules.applications.repository import InMemoryApplicationDraftRepository
from app.modules.applications.review import ApplicationReviewService, ReviewConfirmationRequest
from app.modules.applications.service import ApplicationDraftService
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.catalog.service import CatalogService
from app.modules.documents.models import DocumentChecklistStatus
from app.modules.documents.service import DocumentAssistanceService
from app.modules.forms.service import FormService
from app.modules.identity.models import IdentityAssurance
from app.modules.identity.wallet import DemonstrationWalletService
from app.modules.notifications.models import NotificationKind
from app.modules.notifications.repository import InMemoryNotificationRepository
from app.modules.notifications.service import NotificationService
from app.modules.submission.service import SimulatedSubmissionService
from app.shared.dependencies.applications import (
    get_application_draft_service,
    get_document_assistance_service,
    get_simulated_submission_service,
)
from app.shared.dependencies.authorization import get_authorization_context
from app.shared.dependencies.notifications import get_notification_service
from app.shared.dependencies.wallet import get_demonstration_wallet_service
from app.shared.schemas.domain import AccountRole, AccountStatus


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_form_templates_are_public_versioned_and_localized():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        listing = await client.get(
            "/api/v1/forms/templates", params={"service_id": "srv_passport_ordinary"}
        )
        template = await client.get("/api/v1/forms/templates/passport_demo/1")
        validation = await client.post(
            "/api/v1/forms/templates/passport_demo/1/validate",
            json={
                "language": "si",
                "values": {"application_type": "first", "urgent_service": True},
            },
        )

    assert listing.status_code == 200
    assert [item["template_id"] for item in listing.json()] == ["passport_demo"]
    assert template.status_code == 200
    assert template.json()["version"] == 1
    assert template.json()["is_demo"] is True
    assert validation.status_code == 200
    assert validation.json()["valid"] is True
    assert validation.json()["selected_language"] == "si"


@pytest.mark.anyio
async def test_form_validation_rejects_unbounded_or_unknown_request_values():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        oversized = await client.post(
            "/api/v1/forms/templates/passport_demo/1/validate",
            json={"values": {"unexpected": "x" * 5001}},
        )
        unknown_version = await client.get("/api/v1/forms/templates/passport_demo/9")

    assert oversized.status_code == 422
    assert unknown_version.status_code == 404


@pytest.mark.anyio
async def test_application_draft_routes_require_authenticated_citizen():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        create = await client.post(
            "/api/v1/applications/drafts",
            json={"template_id": "passport_demo", "template_version": 1, "answers": {}},
        )
        listing = await client.get("/api/v1/applications/drafts")
        checklist = await client.get("/api/v1/applications/drafts/not-a-real-draft/documents")
        review = await client.get("/api/v1/applications/drafts/not-a-real-draft/review")

    assert create.status_code == 401
    assert listing.status_code == 401
    assert checklist.status_code == 401
    assert review.status_code == 401


def _citizen_context(uid: str, citizen_id, *, assurance: IdentityAssurance | None = None):
    now = datetime.now(UTC)
    principal = AuthenticatedPrincipal(
        firebase_uid=uid,
        issued_at=now,
        expires_at=now + timedelta(hours=1),
        auth_time=now,
        sign_in_provider="password",
    )
    return AuthorizationContext(
        actor_type=AuthorizationActorType.CITIZEN,
        principal=principal,
        citizen_id=citizen_id,
        roles=frozenset({AccountRole.CITIZEN}),
        account_status=AccountStatus.ACTIVE,
        assurance=assurance or IdentityAssurance(citizen_id=citizen_id, updated_at=now),
    )


@pytest.mark.anyio
async def test_citizen_can_save_resume_update_and_delete_own_draft():
    owner = uuid4()
    context = {"value": _citizen_context("synthetic-draft-owner", owner)}
    service = ApplicationDraftService(InMemoryApplicationDraftRepository(), FormService())
    app.dependency_overrides[get_authorization_context] = lambda: context["value"]
    app.dependency_overrides[get_application_draft_service] = lambda: service
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            created = await client.post(
                "/api/v1/applications/drafts",
                json={"template_id": "passport_demo", "template_version": 1, "answers": {}},
            )
            draft_id = created.json()["draft_id"]
            updated = await client.patch(
                f"/api/v1/applications/drafts/{draft_id}",
                json={
                    "expected_version": 1,
                    "answers": {"application_type": "first"},
                    "status": "in_progress",
                },
            )
            synced = await client.post(
                f"/api/v1/applications/drafts/{draft_id}/sync",
                json={"expected_version": 2, "answers": {"application_type": "first"}},
            )
            resumed = await client.get(f"/api/v1/applications/drafts/{draft_id}")
            stale = await client.patch(
                f"/api/v1/applications/drafts/{draft_id}",
                json={"expected_version": 1, "answers": {}},
            )
            context["value"] = _citizen_context("synthetic-other-owner", uuid4())
            cross_account = await client.get(f"/api/v1/applications/drafts/{draft_id}")
    finally:
        app.dependency_overrides.clear()

    assert created.status_code == 201
    assert updated.status_code == 200 and updated.json()["version"] == 2
    assert synced.status_code == 200 and synced.json()["version"] == 3
    assert synced.json()["status"] == "synced"
    assert resumed.status_code == 200 and resumed.json()["answers"] == {"application_type": "first"}
    assert stale.status_code == 409
    assert cross_account.status_code == 404


@pytest.mark.anyio
async def test_review_confirmation_requires_synthetic_assurance():
    context = {"value": _citizen_context("synthetic-review-owner", uuid4())}
    app.dependency_overrides[get_authorization_context] = lambda: context["value"]
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/applications/drafts/missing-draft/review/confirm",
                json={"expected_version": 1, "citizen_confirmed": True},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "PERMISSION_DENIED"


@pytest.mark.anyio
async def test_document_assistance_api_only_exposes_synthetic_samples_and_corrections():
    owner = uuid4()
    context = {"value": _citizen_context("synthetic-document-owner", owner)}
    repository = InMemoryApplicationDraftRepository()
    forms = FormService()
    drafts = ApplicationDraftService(repository, forms)
    documents = DocumentAssistanceService(
        drafts,
        repository,
        forms,
        CatalogService(InMemoryCatalogRepository()),
    )
    draft = drafts.create(owner, "passport_demo", 1, "en", {})
    app.dependency_overrides[get_authorization_context] = lambda: context["value"]
    app.dependency_overrides[get_application_draft_service] = lambda: drafts
    app.dependency_overrides[get_document_assistance_service] = lambda: documents
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            checklist = await client.get(f"/api/v1/applications/drafts/{draft.draft_id}/documents")
            document_id = checklist.json()["items"][0]["document_id"]
            sample = await client.post(
                f"/api/v1/applications/drafts/{draft.draft_id}/documents/{document_id}/synthetic-sample",
                json={"expected_version": 1},
            )
            reference_id = sample.json()["document"]["reference"]["reference_id"]
            correction = await client.patch(
                f"/api/v1/applications/drafts/{draft.draft_id}/documents/{document_id}/corrections",
                json={
                    "expected_version": 2,
                    "reference_id": reference_id,
                    "corrections": {"sample_code": "DEMO-0012"},
                },
            )
    finally:
        app.dependency_overrides.clear()

    assert checklist.status_code == 200
    assert sample.status_code == 200
    assert sample.json()["document"]["reference"]["is_synthetic"] is True
    assert sample.json()["document"]["sample_extraction"]["fields"]["sample_code"] == "DEMO-0000"
    assert correction.status_code == 200
    assert correction.json()["version"] == 3


@pytest.mark.anyio
async def test_simulated_submission_requires_assurance_and_redacts_private_receipt_fields():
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
    reviews = ApplicationReviewService(drafts, repository, forms, documents)
    submissions = SimulatedSubmissionService(repository, reviews, forms)
    draft = drafts.create(owner, "passport_demo", 1, "en", {})
    draft = drafts.update(
        owner,
        draft.draft_id,
        expected_version=draft.version,
        answers={"application_type": "first", "urgent_service": False},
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
    confirmed = await reviews.confirm(
        owner,
        draft.draft_id,
        ReviewConfirmationRequest(expected_version=draft.version, citizen_confirmed=True),
    )

    context = {"value": _citizen_context("synthetic-submit-owner", owner)}
    app.dependency_overrides[get_authorization_context] = lambda: context["value"]
    app.dependency_overrides[get_application_draft_service] = lambda: drafts
    app.dependency_overrides[get_document_assistance_service] = lambda: documents
    app.dependency_overrides[get_simulated_submission_service] = lambda: submissions
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            path = f"/api/v1/applications/drafts/{draft.draft_id}/simulated-submission"
            payload = {
                "expected_version": confirmed.draft_version,
                "idempotency_key": "submit-demo-key-12345",
            }
            denied = await client.post(path, json=payload)
            context["value"] = _citizen_context(
                "synthetic-submit-owner",
                owner,
                assurance=IdentityAssurance.simulated(
                    citizen_id=owner,
                    attempt_id=uuid4(),
                    at=datetime.now(UTC),
                ),
            )
            submitted = await client.post(path, json=payload)
            replay = await client.post(path, json=payload)
            listing = await client.get("/api/v1/applications/submissions")
            detail = await client.get(f"/api/v1/applications/submissions/{draft.draft_id}")
    finally:
        app.dependency_overrides.clear()

    assert denied.status_code == 403
    assert submitted.status_code == 201
    assert replay.status_code == 201
    assert submitted.json() == replay.json()
    receipt = submitted.json()["receipt"]
    assert receipt["is_simulated"] is True
    assert receipt["real_submission_succeeded"] is False
    assert "owner_id" not in receipt
    assert "idempotency_key_hash" not in receipt
    assert listing.status_code == 200 and len(listing.json()) == 1
    assert detail.status_code == 200


@pytest.mark.anyio
async def test_demonstration_wallet_is_private_and_removes_only_synthetic_reference():
    owner = uuid4()
    context = {"value": _citizen_context("synthetic-wallet-owner", owner)}
    repository = InMemoryApplicationDraftRepository()
    forms = FormService()
    drafts = ApplicationDraftService(repository, forms)
    documents = DocumentAssistanceService(
        drafts,
        repository,
        forms,
        CatalogService(InMemoryCatalogRepository()),
    )
    draft = drafts.create(owner, "passport_demo", 1, "en", {})
    checklist = await documents.get_checklist(owner, draft.draft_id)
    document_id = checklist.items[0].document_id
    sample = await documents.add_synthetic_sample(
        owner,
        draft.draft_id,
        document_id,
        expected_version=draft.version,
    )
    wallet = DemonstrationWalletService(repository, forms)
    app.dependency_overrides[get_authorization_context] = lambda: context["value"]
    app.dependency_overrides[get_demonstration_wallet_service] = lambda: wallet
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/wallet?lang=si")
            reference_id = response.json()["documents"][0]["reference_id"]
            removal = await client.delete(
                f"/api/v1/wallet/documents/{draft.draft_id}/{document_id}/{reference_id}",
                params={"expected_version": sample.draft_version},
            )
            after_removal = await client.get("/api/v1/wallet?lang=si")
            context["value"] = _citizen_context("synthetic-other-wallet-owner", uuid4())
            other_wallet = await client.get("/api/v1/wallet?lang=ta")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["is_demo"] is True
    assert response.json()["assurance"]["disclaimer"].startswith("මෙය")
    assert "sample_extraction" not in response.text
    assert removal.status_code == 200
    assert removal.json()["draft_version"] == sample.draft_version + 1
    assert after_removal.status_code == 200 and after_removal.json()["documents"] == []
    assert other_wallet.status_code == 200 and other_wallet.json()["documents"] == []


@pytest.mark.anyio
async def test_notifications_api_is_authenticated_localized_and_owner_scoped():
    owner = uuid4()
    context = {"value": _citizen_context("synthetic-notification-owner", owner)}
    repository = InMemoryNotificationRepository()
    service = NotificationService(repository)
    service.publish_once(owner, "draft-event-demo", NotificationKind.DRAFT_CREATED, "en")
    app.dependency_overrides[get_authorization_context] = lambda: context["value"]
    app.dependency_overrides[get_notification_service] = lambda: service
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            listing = await client.get("/api/v1/notifications?lang=ta")
            notification_id = listing.json()["items"][0]["notification_id"]
            marked = await client.post(f"/api/v1/notifications/{notification_id}/read")
            context["value"] = _citizen_context("synthetic-notification-other", uuid4())
            cross_account = await client.post(f"/api/v1/notifications/{notification_id}/read")
    finally:
        app.dependency_overrides.clear()

    assert listing.status_code == 200 and listing.headers["cache-control"] == "no-store"
    assert listing.json()["items"][0]["language"] == "ta"
    assert marked.status_code == 200 and marked.json()["is_read"] is True
    assert cross_account.status_code == 404
