"""Database access for trips and blocked starts. Every function takes company_id (D-09)."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.pagination import PageParams, paginate
from app.trips.models import BlockedStartEvent, Trip
from app.trips.schemas import TripFilters

TRIP_SORTS = {
    "id": Trip.id,
    "planned_date": Trip.planned_date,
    "status": Trip.status,
    "created_at": Trip.created_at,
}


def get_trip(session: Session, company_id: int, trip_id: int) -> Trip | None:
    return session.scalar(select(Trip).where(Trip.id == trip_id, Trip.company_id == company_id))


def list_trips(session: Session, company_id: int, filters: TripFilters,
               params: PageParams) -> tuple[list[Trip], int]:
    query = select(Trip).where(Trip.company_id == company_id)
    if filters.status is not None:
        query = query.where(Trip.status == filters.status)
    if filters.driver_id is not None:
        query = query.where(Trip.driver_id == filters.driver_id)
    if filters.planned_from is not None:
        query = query.where(Trip.planned_date >= filters.planned_from)
    if filters.planned_to is not None:
        query = query.where(Trip.planned_date <= filters.planned_to)
    return paginate(session, query, params, TRIP_SORTS, "planned_date", Trip.id)


def has_started_trip(session: Session, company_id: int, *, driver_id: int | None = None,
                     truck_id: int | None = None, except_trip: int) -> bool:
    query = select(Trip.id).where(
        Trip.company_id == company_id, Trip.status == "started", Trip.id != except_trip)
    if driver_id is not None:
        query = query.where(Trip.driver_id == driver_id)
    if truck_id is not None:
        query = query.where(Trip.truck_id == truck_id)
    return session.scalar(query.limit(1)) is not None


def record_blocked_start(session: Session, company_id: int, driver_id: int, trip_id: int,
                         failures: list[str], now: datetime) -> None:
    """One event per refused start; the caller commits it."""
    session.add(BlockedStartEvent(
        company_id=company_id, driver_id=driver_id, trip_id=trip_id,
        occurred_at=now, failures=failures,
    ))


def count_blocked_starts(session: Session, company_id: int, driver_id: int,
                         since_utc: datetime) -> int:
    """Blocked starts of a driver from a moment until now (the blocked_starts fact)."""
    return session.scalar(
        select(func.count()).select_from(BlockedStartEvent).where(
            BlockedStartEvent.company_id == company_id,
            BlockedStartEvent.driver_id == driver_id,
            BlockedStartEvent.occurred_at >= since_utc,
        )
    ) or 0
