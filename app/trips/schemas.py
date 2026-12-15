"""Trip bodies and list filters (SRS-TRP-01, SRS-LST-02)."""

from dataclasses import dataclass
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.core.schemas import DhakaDateTime

TripStatus = Literal["assigned", "started", "completed", "cancelled"]
Place = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class TripCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "truck_id": 3, "driver_id": 7, "origin": "Dhaka", "destination": "Chattogram",
        "planned_date": "2026-12-20",
    }]})

    truck_id: int
    driver_id: int
    origin: Place
    destination: Place
    planned_date: date


class TripOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, json_schema_extra={"examples": [{
        "id": 12, "company_id": 1, "truck_id": 3, "driver_id": 7,
        "origin": "Dhaka", "destination": "Chattogram", "planned_date": "2026-12-20",
        "status": "started", "created_at": "2026-12-14T10:00:00+06:00",
        "started_at": "2026-12-20T07:15:00+06:00", "completed_at": None, "cancelled_at": None,
    }]})

    id: int
    company_id: int
    truck_id: int
    driver_id: int
    origin: str
    destination: str
    planned_date: date
    status: TripStatus
    created_at: DhakaDateTime
    started_at: DhakaDateTime | None
    completed_at: DhakaDateTime | None
    cancelled_at: DhakaDateTime | None


@dataclass(frozen=True)
class TripFilters:
    status: str | None = None
    driver_id: int | None = None
    planned_from: date | None = None
    planned_to: date | None = None
