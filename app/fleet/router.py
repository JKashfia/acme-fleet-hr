"""Routes for trucks (fleet managers) and drivers (fleet managers write, HR officers read)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.auth.dependencies import CurrentUser, fleet_manager_only, staff_only
from app.core.database import SessionDep
from app.core.errors import error_responses
from app.core.pagination import Page, PageDep, page_of
from app.fleet import service
from app.fleet.schemas import (
    DriverCreate,
    DriverOut,
    DriverUpdate,
    TruckCreate,
    TruckOut,
    TruckUpdate,
)

router = APIRouter(prefix="/api/v1")

FleetManager = Annotated[CurrentUser, Depends(fleet_manager_only)]
Staff = Annotated[CurrentUser, Depends(staff_only)]

_DUP_PLATE = {409: ("DUPLICATE", {"field": "plate_number"})}
_DUP_LICENCE = {409: ("DUPLICATE", {"field": "licence_number"})}
_BAD_SORT = {422: ("VALIDATION_ERROR", {"fields": [
    {"field": "sort", "location": "query", "reason": "Sort by one of: id, plate_number"}]})}


# Trucks

@router.get("/trucks", tags=["Trucks"], response_model=Page[TruckOut], summary="List trucks",
            description="Paged and sorted; q searches the plate number. "
                        "Sort by id, plate_number, registration_expiry or insurance_expiry.",
            responses=error_responses(401, 403, 422, examples=_BAD_SORT))
def list_trucks(user: FleetManager, session: SessionDep, page: PageDep,
                q: Annotated[str | None, Query(max_length=100,
                                               description="Part of a plate number")] = None):
    items, total = service.list_trucks(session, user.company_id, q, page)
    return page_of(items, page, total)


@router.post("/trucks", tags=["Trucks"], status_code=201, response_model=TruckOut,
             summary="Add a truck",
             responses=error_responses(401, 403, 409, 422, examples=_DUP_PLATE))
def create_truck(body: TruckCreate, user: FleetManager, session: SessionDep):
    return service.create_truck(session, user.company_id, body)


@router.get("/trucks/{truck_id}", tags=["Trucks"], response_model=TruckOut, summary="View a truck",
            responses=error_responses(401, 403, 404))
def get_truck(truck_id: int, user: FleetManager, session: SessionDep):
    return service.get_truck(session, user.company_id, truck_id)


@router.patch("/trucks/{truck_id}", tags=["Trucks"], response_model=TruckOut,
              summary="Update a truck",
              responses=error_responses(401, 403, 404, 409, 422, examples=_DUP_PLATE))
def update_truck(truck_id: int, body: TruckUpdate, user: FleetManager, session: SessionDep):
    return service.update_truck(session, user.company_id, truck_id, body)


# Drivers

@router.get("/drivers", tags=["Drivers"], response_model=Page[DriverOut], summary="List drivers",
            description="Paged and sorted; q searches the full name, in English or Bangla. "
                        "Sort by id, full_name, licence_number or licence_expiry.",
            responses=error_responses(401, 403, 422, examples=_BAD_SORT))
def list_drivers(user: Staff, session: SessionDep, page: PageDep,
                 q: Annotated[str | None, Query(max_length=100,
                                                description="Part of a name")] = None):
    items, total = service.list_drivers(session, user.company_id, q, page)
    return page_of(items, page, total)


@router.post("/drivers", tags=["Drivers"], status_code=201, response_model=DriverOut,
             summary="Add a driver",
             responses=error_responses(401, 403, 409, 422, examples=_DUP_LICENCE))
def create_driver(body: DriverCreate, user: FleetManager, session: SessionDep):
    return service.create_driver(session, user.company_id, body)


@router.get("/drivers/{driver_id}", tags=["Drivers"], response_model=DriverOut,
            summary="View a driver", responses=error_responses(401, 403, 404))
def get_driver(driver_id: int, user: Staff, session: SessionDep):
    return service.get_driver(session, user.company_id, driver_id)


@router.patch("/drivers/{driver_id}", tags=["Drivers"], response_model=DriverOut,
              summary="Update a driver",
              responses=error_responses(401, 403, 404, 409, 422, examples=_DUP_LICENCE))
def update_driver(driver_id: int, body: DriverUpdate, user: FleetManager, session: SessionDep):
    return service.update_driver(session, user.company_id, driver_id, body)
