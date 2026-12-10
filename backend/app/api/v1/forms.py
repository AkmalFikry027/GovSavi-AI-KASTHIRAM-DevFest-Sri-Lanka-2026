"""Versioned dynamic form templates and validation API."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.core.security.authorization import AuthorizationContext, Permission
from app.modules.forms.models import FormTemplate, FormValidationResult
from app.modules.forms.schemas import FormValidationRequest
from app.modules.forms.service import FormService
from app.shared.dependencies.authorization import require_permission
from app.shared.dependencies.rate_limiting import rate_limit

router = APIRouter(
    prefix="/forms",
    tags=["Dynamic Forms"],
    dependencies=[Depends(rate_limit("forms", "public"))],
)


def get_form_service() -> FormService:
    return FormService()


@router.get("/templates", response_model=tuple[FormTemplate, ...])
def list_form_templates(
    _access: Annotated[
        AuthorizationContext, Depends(require_permission(Permission.PUBLIC_SERVICE_DISCOVERY))
    ],
    service: Annotated[FormService, Depends(get_form_service)],
    service_id: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
) -> tuple[FormTemplate, ...]:
    return service.list_templates(service_id)


@router.get("/templates/{template_id}/{version}", response_model=FormTemplate)
def get_form_template(
    template_id: str,
    version: int,
    _access: Annotated[
        AuthorizationContext, Depends(require_permission(Permission.PUBLIC_SERVICE_DISCOVERY))
    ],
    service: Annotated[FormService, Depends(get_form_service)],
) -> FormTemplate:
    return service.get_template(template_id, version)


@router.post("/templates/{template_id}/{version}/validate", response_model=FormValidationResult)
def validate_form(
    template_id: str,
    version: int,
    payload: FormValidationRequest,
    response: Response,
    _access: Annotated[
        AuthorizationContext, Depends(require_permission(Permission.PUBLIC_SERVICE_DISCOVERY))
    ],
    service: Annotated[FormService, Depends(get_form_service)],
) -> FormValidationResult:
    response.headers["Cache-Control"] = "no-store"
    return service.validate(template_id, version, payload.language, payload.values)
