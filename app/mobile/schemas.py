"""Bodies for the driver's home screen (SRS-MOB-01)."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.core.schemas import DhakaDateTime


class DocumentStatus(BaseModel):
    expiry_date: date
    valid_today: bool
    days_to_expiry: int


class MobileDriver(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    phone: str
    email: str
    language: Literal["en", "bn"]
    licence_number: str


class MobileTruck(BaseModel):
    id: int
    plate_number: str
    registration: DocumentStatus
    insurance: DocumentStatus


class MobileTrip(BaseModel):
    id: int
    origin: str
    destination: str
    planned_date: date
    status: Literal["assigned", "started"]
    started_at: DhakaDateTime | None
    truck: MobileTruck


_DOC = {"expiry_date": "2027-02-01", "valid_today": True, "days_to_expiry": 49}


class MobileHome(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "driver": {"id": 7, "full_name": "আবদুল করিম", "phone": "+8801711000001",
                   "email": "karim@example.com", "language": "bn",
                   "licence_number": "DK-0042317"},
        "licence": {"expiry_date": "2026-12-14", "valid_today": False, "days_to_expiry": 0},
        "trips": [{
            "id": 12, "origin": "Dhaka", "destination": "Chattogram",
            "planned_date": "2026-12-14", "status": "assigned", "started_at": None,
            "truck": {"id": 3, "plate_number": "DHA-11-2233", "registration": _DOC,
                      "insurance": _DOC},
        }],
        "server_date_dhaka": "2026-12-14",
    }]})

    driver: MobileDriver
    licence: DocumentStatus
    trips: list[MobileTrip]
    server_date_dhaka: date
