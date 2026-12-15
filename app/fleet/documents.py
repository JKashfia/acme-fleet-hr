"""Which documents are not valid on a day (D-01, SRS-TRP-02)."""

from datetime import date
from typing import TypedDict

from app.core.dates import is_valid_on
from app.fleet.models import Driver, Truck


class DocumentFailure(TypedDict):
    document: str
    expiry_date: str
    code: str


def check_documents(driver: Driver, truck: Truck, day: date) -> list[DocumentFailure]:
    """Every document that is not valid on the day, with its expiry date and code."""
    documents = (
        ("driver_licence", driver.licence_expiry, "LICENCE_EXPIRED"),
        ("truck_registration", truck.registration_expiry, "REGISTRATION_EXPIRED"),
        ("truck_insurance", truck.insurance_expiry, "INSURANCE_EXPIRED"),
    )
    return [
        DocumentFailure(document=name, expiry_date=expiry.isoformat(), code=code)
        for name, expiry, code in documents
        if not is_valid_on(expiry, day)
    ]
