"""The driver's home screen in one call (US-03, SRS-MOB-01)."""

from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import CurrentUser
from app.core.dates import dhaka_date, is_valid_on
from app.core.errors import AppError
from app.fleet import repository as fleet_repository
from app.fleet.models import Truck
from app.mobile.schemas import DocumentStatus, MobileDriver, MobileHome, MobileTrip, MobileTruck
from app.trips.models import Trip


def document_status(expiry: date, today: date) -> DocumentStatus:
    """Validity today (D-01) and calendar days left; 0 on the expiry date itself."""
    return DocumentStatus(
        expiry_date=expiry, valid_today=is_valid_on(expiry, today),
        days_to_expiry=(expiry - today).days,
    )


def home(session: Session, user: CurrentUser, now: datetime) -> MobileHome:
    today = dhaka_date(now)
    driver = fleet_repository.get_driver(session, user.company_id, user.driver_id or 0)
    if driver is None:
        raise AppError("NOT_FOUND", 404)
    rows = session.execute(
        select(Trip, Truck)
        .join(Truck, Truck.id == Trip.truck_id)
        .where(
            Trip.company_id == user.company_id,
            Trip.driver_id == driver.id,
            Trip.status.in_(("assigned", "started")),
        )
        .order_by(Trip.planned_date, Trip.id)
    ).all()
    trips = [
        MobileTrip(
            id=trip.id, origin=trip.origin, destination=trip.destination,
            planned_date=trip.planned_date, status=trip.status, started_at=trip.started_at,
            truck=MobileTruck(
                id=truck.id, plate_number=truck.plate_number,
                registration=document_status(truck.registration_expiry, today),
                insurance=document_status(truck.insurance_expiry, today),
            ),
        )
        for trip, truck in rows
    ]
    return MobileHome(
        driver=MobileDriver.model_validate(driver),
        licence=document_status(driver.licence_expiry, today),
        trips=trips,
        server_date_dhaka=today,
    )
