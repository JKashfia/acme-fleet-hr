"""Routes for trips (fleet managers). Drivers start and complete trips on /mobile/v1."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.auth.dependencies import CurrentUser, fleet_manager_only
from app.core.clock import ClockDep
from app.core.database import SessionDep
from app.core.dates import dhaka_date
from app.core.errors import error_responses
from app.core.pagination import Page, PageDep, page_of
from app.trips import service
from app.trips.schemas import TripCreate, TripFilters, TripOut, TripStatus

router = APIRouter(prefix="/api/v1/trips", tags=["Trips"])

FleetManager = Annotated[CurrentUser, Depends(fleet_manager_only)]

_ASSIGN_ERRORS = {
    404: ("NOT_FOUND", {"field": "truck_id"}),
    422: ("TRIP_BLOCKED", {"failures": [{
        "document": "truck_insurance", "expiry_date": "2026-12-20", "code": "INSURANCE_EXPIRED",
    }]}),
}
_INVALID_MOVE = {409: ("TRIP_INVALID_STATE", {"status": "started", "target": "cancelled"})}


@router.get("", response_model=Page[TripOut], summary="List trips",
            description="Paged and sorted (id, planned_date, status, created_at); filter by "
                        "status, driver_id and a planned date range.",
            responses=error_responses(401, 403, 422))
def list_trips(
    user: FleetManager, session: SessionDep, page: PageDep,
    status: Annotated[TripStatus | None, Query()] = None,
    driver_id: Annotated[int | None, Query()] = None,
    planned_from: Annotated[date | None, Query(description="Earliest planned date")] = None,
    planned_to: Annotated[date | None, Query(description="Latest planned date")] = None,
):
    filters = TripFilters(status, driver_id, planned_from, planned_to)
    items, total = service.list_trips(session, user.company_id, filters, page)
    return page_of(items, page, total)


@router.post("", status_code=201, response_model=TripOut, summary="Assign a trip",
             description="Refused with 422 TRIP_BLOCKED, listing every failing document, if "
                         "the licence, registration or insurance is not valid on the planned "
                         "date; 422 PLANNED_DATE_IN_PAST if the date is before today (Dhaka).",
             responses=error_responses(401, 403, 404, 422, examples=_ASSIGN_ERRORS))
def assign_trip(body: TripCreate, user: FleetManager, session: SessionDep, clock: ClockDep):
    now = clock.now_utc()
    return service.assign_trip(session, user.company_id, body, dhaka_date(now), now)


@router.get("/{trip_id}", response_model=TripOut, summary="View a trip",
            responses=error_responses(401, 403, 404))
def get_trip(trip_id: int, user: FleetManager, session: SessionDep):
    return service.get_trip(session, user.company_id, trip_id)


@router.post("/{trip_id}/cancel", response_model=TripOut, summary="Cancel an assigned trip",
             responses=error_responses(401, 403, 404, 409, examples=_INVALID_MOVE))
def cancel_trip(trip_id: int, user: FleetManager, session: SessionDep, clock: ClockDep):
    return service.cancel_trip(session, user.company_id, trip_id, clock.now_utc())
