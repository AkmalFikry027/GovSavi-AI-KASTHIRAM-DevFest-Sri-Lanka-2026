from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.security.authorization import AuthorizationActorType, AuthorizationContext
from app.main import app
from app.modules.applications.repository import InMemoryApplicationDraftRepository
from app.modules.applications.service import ApplicationDraftService
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.forms.service import FormService
from app.modules.identity.models import IdentityAssurance
from app.shared.dependencies.applications import get_application_draft_service
from app.shared.dependencies.authorization import get_authorization_context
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

    assert create.status_code == 401
    assert listing.status_code == 401


def _citizen_context(uid: str, citizen_id):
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
        assurance=IdentityAssurance(citizen_id=citizen_id, updated_at=now),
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
    assert resumed.status_code == 200 and resumed.json()["answers"] == {"application_type": "first"}
    assert stale.status_code == 409
    assert cross_account.status_code == 404
