from fastapi import APIRouter, HTTPException

from .service import Service, get_service

router = APIRouter(prefix="/api/v1/services", tags=["services"])


@router.get("/{service_id}", response_model=Service)
def service_detail(service_id: str) -> Service:
    service = get_service(service_id)
    if service is None:
        raise HTTPException(status_code=404, detail="Service is unavailable")
    return service
