from typing import Literal

from pydantic import BaseModel

ServiceId = Literal["PASSPORT", "TIN", "BIRTH_CERTIFICATE", "PENSION"]


class Service(BaseModel):
    id: ServiceId
    name: str
    department: str
    official_url: str
    demo: bool = True


SERVICES: dict[str, Service] = {
    "PASSPORT": Service(id="PASSPORT", name="Passport practice application", department="Department of Immigration and Emigration", official_url="https://www.immigration.gov.lk/"),
    "TIN": Service(id="TIN", name="TIN registration practice", department="Inland Revenue Department", official_url="https://www.ird.gov.lk/"),
    "BIRTH_CERTIFICATE": Service(id="BIRTH_CERTIFICATE", name="Birth certificate copy practice request", department="Registrar General's Department", official_url="https://www.rgd.gov.lk/"),
    "PENSION": Service(id="PENSION", name="Pension life certificate practice", department="Department of Pensions", official_url="https://www.pensions.gov.lk/"),
}


def get_service(service_id: str) -> Service | None:
    return SERVICES.get(service_id.upper())
