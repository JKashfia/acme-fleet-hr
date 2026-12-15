"""Trip assignment, cancel, start and complete (US-02, US-04; SRS-TRP-01 to SRS-TRP-06).

Status moves: assigned -> started (driver), started -> completed (driver),
assigned -> cancelled (fleet manager). Any other move is 409 TRIP_INVALID_STATE.
"""

from datetime import date, datetime

from sqlalchemy.orm import Session

from app.core.dates import dhaka_date
from app.core.errors import AppError
from app.core.pagination import PageParams
from app.fleet import repository as fleet_repository
from app.fleet.documents import check_documents
from app.trips import repository
from app.trips.models import Trip
from app.trips.schemas import TripCreate, TripFilters


def _not_found(field: str | None = None) -> AppError:
    return AppError("NOT_FOUND", 404, details={"field": field} if field else None)


def _invalid_move(trip: Trip, target: str) -> AppError:
    return AppError("TRIP_INVALID_STATE", 409,
                    details={"status": trip.status, "target": target},
                    values={"status": trip.status, "target": target})


def get_trip(session: Session, company_id: int, trip_id: int) -> Trip:
    trip = repository.get_trip(session, company_id, trip_id)
    if trip is None:
        raise _not_found()
    return trip


def assign_trip(session: Session, company_id: int, data: TripCreate, today: date,
                now: datetime) -> Trip:
    """Create an assigned trip if every document is valid on the planned date (D-05)."""
    if data.planned_date < today:
        raise AppError("PLANNED_DATE_IN_PAST", 422, details={"fields": [{
            "field": "planned_date", "location": "body",
            "reason": f"Must be today ({today.isoformat()}) or later",
        }]})
    truck = fleet_repository.get_truck(session, company_id, data.truck_id)
    if truck is None:
        raise _not_found("truck_id")
    driver = fleet_repository.get_driver(session, company_id, data.driver_id)
    if driver is None:
        raise _not_found("driver_id")
    failures = check_documents(driver, truck, data.planned_date)
    if failures:
        raise AppError("TRIP_BLOCKED", 422, details={"failures": failures})
    trip = Trip(company_id=company_id, status="assigned", created_at=now, **data.model_dump())
    session.add(trip)
    session.commit()
    session.refresh(trip)
    return trip


def cancel_trip(session: Session, company_id: int, trip_id: int, now: datetime) -> Trip:
    trip = get_trip(session, company_id, trip_id)
    if trip.status != "assigned":
        raise _invalid_move(trip, "cancelled")
    trip.status = "cancelled"
    trip.cancelled_at = now
    session.commit()
    session.refresh(trip)
    return trip


def list_trips(session: Session, company_id: int, filters: TripFilters,
               params: PageParams) -> tuple[list[Trip], int]:
    return repository.list_trips(session, company_id, filters, params)


def _drivers_trip(session: Session, company_id: int, driver_id: int, trip_id: int) -> Trip:
    """A driver only sees their own trips; anyone else's answer 404 (D-09)."""
    trip = repository.get_trip(session, company_id, trip_id)
    if trip is None or trip.driver_id != driver_id:
        raise _not_found()
    return trip


def start_trip(session: Session, company_id: int, driver_id: int, trip_id: int,
               now: datetime) -> Trip:
    """Start an assigned trip after re-checking documents on today's Dhaka date (D-05).

    Does not commit: the caller commits, so the trip change, or the blocked-start
    event of a refused start, is saved together with the idempotency record (D-06).
    """
    trip = _drivers_trip(session, company_id, driver_id, trip_id)
    if trip.status != "assigned":
        raise _invalid_move(trip, "started")
    if repository.has_started_trip(session, company_id, driver_id=driver_id, except_trip=trip.id):
        raise AppError("DRIVER_BUSY", 409)
    if repository.has_started_trip(session, company_id, truck_id=trip.truck_id,
                                   except_trip=trip.id):
        raise AppError("TRUCK_BUSY", 409)

    driver = fleet_repository.get_driver(session, company_id, trip.driver_id)
    truck = fleet_repository.get_truck(session, company_id, trip.truck_id)
    failures = check_documents(driver, truck, dhaka_date(now))
    if failures:
        repository.record_blocked_start(
            session, company_id, driver_id, trip.id, [f["code"] for f in failures], now)
        raise AppError("TRIP_BLOCKED", 422, details={"failures": failures})

    trip.status = "started"
    trip.started_at = now
    return trip


def complete_trip(session: Session, company_id: int, driver_id: int, trip_id: int,
                  now: datetime) -> Trip:
    """Complete a started trip. Does not commit (see start_trip)."""
    trip = _drivers_trip(session, company_id, driver_id, trip_id)
    if trip.status != "started":
        raise _invalid_move(trip, "completed")
    trip.status = "completed"
    trip.completed_at = now
    return trip
