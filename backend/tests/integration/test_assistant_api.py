"""Public assistant API integration tests with entirely synthetic local dependencies."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions import AuthenticationRequiredError
from app.core.security.authorization import AuthorizationPolicy
from app.core.security.safety_policy import SafetyPolicy
from app.main import create_app
from app.modules.assistant.service import AssistantService
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.knowledge.catalog_adapter import CatalogueAdapter
from app.modules.knowledge.fixtures import get_demo_knowledge_documents
from app.modules.knowledge.repository import InMemoryKnowledgeRepository
from app.modules.knowledge.retrieval import MultilingualRetrievalEngine
from app.modules.knowledge.review_registry import InMemoryReviewRegistry
from app.shared.dependencies.assistant import (
    get_assistant_knowledge_repository,
    get_assistant_review_registry,
    get_assistant_service,
)
from app.shared.dependencies.authentication import optional_authentication


def test_real_dependency_factory_constructs_service_without_cloud_calls() -> None:
    application = create_app(_settings())
    application.dependency_overrides[get_assistant_knowledge_repository] = lambda: (
        InMemoryKnowledgeRepository(get_demo_knowledge_documents())
    )
    application.dependency_overrides[get_assistant_review_registry] = lambda: (
        InMemoryReviewRegistry(reviewers={}, evidence=())
    )
    with TestClient(application) as client:
        response = client.post(
            "/api/v1/assistant/answers",
            json={"question": "Tell me about a birth certificate", "preferred_language": "en"},
        )
    assert response.status_code == 200
    assert response.json()["status"] == "synthetic_demonstration"


class ProviderMustStayDisabled:
    async def generate(self, prompt: str) -> str:
        raise AssertionError("Gemini must not be called by the deterministic demo")


def _settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "_env_file": None,
        "app_env": "testing",
        "demo_mode": True,
        "ai_synthetic_demo_enabled": True,
    }
    values.update(overrides)
    return Settings(**values)


def _service(settings: Settings) -> AssistantService:
    safety = SafetyPolicy(settings)
    knowledge = InMemoryKnowledgeRepository(get_demo_knowledge_documents())
    reviews = InMemoryReviewRegistry(reviewers={}, evidence=())
    retrieval = MultilingualRetrievalEngine(
        repository=knowledge,
        review_registry=reviews,
        safety_policy=safety,
        catalogue_adapter=CatalogueAdapter(InMemoryCatalogRepository(), safety),
    )
    return AssistantService(
        settings=settings,
        safety_policy=safety,
        authorization_policy=AuthorizationPolicy(safety),
        retrieval=retrieval,
        repository=knowledge,
        review_registry=reviews,
        provider=ProviderMustStayDisabled(),
    )


def _client(*, authenticated: bool = False) -> TestClient:
    settings = _settings()
    application = create_app(settings)
    application.dependency_overrides[get_assistant_service] = lambda: _service(settings)
    if authenticated:
        from app.modules.auth.models import AuthenticatedPrincipal

        issued = datetime.now(UTC)
        principal = AuthenticatedPrincipal(
            firebase_uid="synthetic-test-user",
            issued_at=issued,
            expires_at=issued + timedelta(hours=1),
            auth_time=issued,
            sign_in_provider="password",
        )
        application.dependency_overrides[optional_authentication] = lambda: principal
    else:
        application.dependency_overrides[optional_authentication] = lambda: None
    return TestClient(application)


@pytest.mark.parametrize(
    ("language", "question"),
    [
        ("en", "Tell me about a birth certificate"),
        ("si", "උප්පැන්න සහතිකය ගැන කියන්න"),
        ("ta", "பிறப்புச் சான்றிதழ் பற்றி சொல்லுங்கள்"),
    ],
)
def test_guest_receives_cited_synthetic_answer_in_requested_language(
    language: str, question: str
) -> None:
    with _client() as client:
        response = client.post(
            "/api/v1/assistant/answers",
            json={"question": question, "preferred_language": language},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "synthetic_demonstration"
    assert body["language"] == language
    assert body["is_demonstration"] is True
    assert body["answer"]
    assert body["citations"]
    assert all(citation["is_synthetic_demo"] for citation in body["citations"])
    assert response.headers["cache-control"] == "no-store"


def test_authenticated_user_can_ask_public_guidance_without_account_context() -> None:
    with _client(authenticated=True) as client:
        response = client.post(
            "/api/v1/assistant/answers",
            json={"question": "Tell me about a birth certificate", "preferred_language": "en"},
        )

    assert response.status_code == 200
    assert response.json()["status"] == "synthetic_demonstration"


def test_invalid_supplied_authentication_is_not_downgraded_to_guest() -> None:
    settings = _settings()
    application = create_app(settings)
    application.dependency_overrides[get_assistant_service] = lambda: _service(settings)

    def reject_invalid_token() -> None:
        raise AuthenticationRequiredError()

    application.dependency_overrides[optional_authentication] = reject_invalid_token
    with TestClient(application) as client:
        response = client.post(
            "/api/v1/assistant/answers",
            json={"question": "Tell me about a birth certificate", "preferred_language": "en"},
        )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"


@pytest.mark.parametrize(
    "payload",
    [
        {"question": "Tell me about a birth certificate", "preferred_language": "fr"},
        {"question": "x" * 2001, "preferred_language": "en"},
    ],
)
def test_unsupported_language_and_oversized_question_use_safe_validation_envelope(
    payload: dict[str, str],
) -> None:
    with _client() as client:
        response = client.post("/api/v1/assistant/answers", json=payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_REQUEST"


def test_sensitive_question_is_rejected_without_echoing_sensitive_value() -> None:
    sensitive = "199012345678"
    with _client() as client:
        response = client.post(
            "/api/v1/assistant/answers",
            json={"question": f"My NIC is {sensitive}", "preferred_language": "en"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "sensitive_input_rejected"
    assert sensitive not in response.text


def test_provider_failure_is_safe_and_does_not_fall_back_to_synthetic_data() -> None:
    settings = _settings(ai_synthetic_demo_enabled=False, demo_mode=False)
    safety = SafetyPolicy(settings)
    knowledge = InMemoryKnowledgeRepository([])
    reviews = InMemoryReviewRegistry(reviewers={}, evidence=())

    class BrokenRepository:
        async def retrieve(self, request):  # type: ignore[no-untyped-def]
            raise RuntimeError("private repository details")

    service = AssistantService(
        settings=settings,
        safety_policy=safety,
        authorization_policy=AuthorizationPolicy(safety),
        retrieval=BrokenRepository(),  # type: ignore[arg-type]
        repository=knowledge,
        review_registry=reviews,
        provider=ProviderMustStayDisabled(),
    )
    application = create_app(settings)
    application.dependency_overrides[get_assistant_service] = lambda: service
    application.dependency_overrides[optional_authentication] = lambda: None
    with TestClient(application) as client:
        response = client.post(
            "/api/v1/assistant/answers",
            json={"question": "Tell me about a birth certificate", "preferred_language": "en"},
        )

    assert response.status_code == 200
    assert response.json()["status"] == "retrieval_unavailable"
    assert "private repository details" not in response.text
