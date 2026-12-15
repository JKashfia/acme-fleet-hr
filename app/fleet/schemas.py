"""Truck and driver bodies (SRS-FLT-01, SRS-FLT-02).

A company_id sent in a body is ignored: records always go to the caller's company.
For PATCH, a field may be left out, but a required field cannot be set to null.
"""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Plate = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Phone = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\+?[0-9 \-]{6,20}$")]
Email = Annotated[str, StringConstraints(
    strip_whitespace=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]
Licence = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
Language = Literal["en", "bn"]

_TRUCK_EXAMPLE = {
    "plate_number": "DHA-11-2233",
    "registration_expiry": "2027-03-01",
    "insurance_expiry": "2027-02-01",
}
_DRIVER_EXAMPLE = {
    "full_name": "করিম উদ্দিন",
    "phone": "+8801711000001",
    "email": "karim@example.com",
    "language": "bn",
    "licence_number": "DK-0042317",
    "licence_expiry": "2027-08-31",
}


class TruckCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [_TRUCK_EXAMPLE]})

    plate_number: Plate
    registration_expiry: date
    insurance_expiry: date


class TruckUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"insurance_expiry": "2028-02-01"}]}
    )

    # Defaults are not validated, so leaving a field out is fine, but null is refused.
    plate_number: Plate = Field(default=None)
    registration_expiry: date = Field(default=None)
    insurance_expiry: date = Field(default=None)


class TruckOut(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={"examples": [{"id": 1, "company_id": 1, **_TRUCK_EXAMPLE}]},
    )

    id: int
    company_id: int
    plate_number: str
    registration_expiry: date
    insurance_expiry: date


class DriverCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [_DRIVER_EXAMPLE]})

    full_name: Name
    phone: Phone
    email: Email
    language: Language
    licence_number: Licence
    licence_expiry: date


class DriverUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"licence_expiry": "2029-08-31"}]})

    full_name: Name = Field(default=None)
    phone: Phone = Field(default=None)
    email: Email = Field(default=None)
    language: Language = Field(default=None)
    licence_number: Licence = Field(default=None)
    licence_expiry: date = Field(default=None)


class DriverOut(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={"examples": [{"id": 7, "company_id": 1, **_DRIVER_EXAMPLE}]},
    )

    id: int
    company_id: int
    full_name: str
    phone: str
    email: str
    language: Language
    licence_number: str
    licence_expiry: date
