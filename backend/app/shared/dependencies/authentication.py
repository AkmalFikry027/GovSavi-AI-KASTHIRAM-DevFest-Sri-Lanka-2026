"""Opt-in sync dependencies: FastAPI runs verification in its worker threadpool."""

from typing import Annotated

from fastapi import Depends, Request

from app.core.exceptions import AuthenticationRequiredError
from app.core.security.safety_policy import SafetyPolicy, get_safety_policy
from app.integrations.firebase.provider import FirebaseAppProvider, get_firebase_provider
from app.integrations.firebase.revocation import FirebaseSessionRevoker
from app.modules.auth.bearer import extract_bearer_token
from app.modules.auth.models import AuthenticatedPrincipal
from app.modules.auth.revocation import SessionRevocationService
from app.modules.auth.service import FirebaseTokenVerifier
from app.modules.users.repository import CitizenRepository
from app.shared.dependencies.accounts import get_citizen_repository


def get_token_verifier(
    provider: Annotated[FirebaseAppProvider, Depends(get_firebase_provider)],
) -> FirebaseTokenVerifier:
    return FirebaseTokenVerifier(provider)


def optional_authentication(
    request: Request,
    verifier: Annotated[FirebaseTokenVerifier, Depends(get_token_verifier)],
) -> AuthenticatedPrincipal | None:
    token = extract_bearer_token(request)
    if token is None:
        return None
    return verifier.verify(token)


def required_authentication(
    principal: Annotated[AuthenticatedPrincipal | None, Depends(optional_authentication)],
) -> AuthenticatedPrincipal:
    if principal is None:
        raise AuthenticationRequiredError()
    return principal


def get_session_revoker(
    provider: Annotated[FirebaseAppProvider, Depends(get_firebase_provider)],
) -> FirebaseSessionRevoker:
    return FirebaseSessionRevoker(provider)


def get_session_revocation_service(
    repository: Annotated[CitizenRepository, Depends(get_citizen_repository)],
    revoker: Annotated[FirebaseSessionRevoker, Depends(get_session_revoker)],
    safety_policy: Annotated[SafetyPolicy, Depends(get_safety_policy)],
) -> SessionRevocationService:
    return SessionRevocationService(repository, revoker, safety_policy)
