"""Trucks and drivers within the caller's company (US-01, D-09)."""

from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.pagination import PageParams
from app.fleet import repository
from app.fleet.models import Driver, Truck
from app.fleet.schemas import DriverCreate, DriverUpdate, TruckCreate, TruckUpdate


def _duplicate(field: str) -> AppError:
    return AppError("DUPLICATE", 409, details={"field": field}, values={"field": field})


def _commit(session: Session, obj: Any, field: str) -> None:
    """Commit; a unique clash that slipped past the check (a race) is still a 409."""
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise _duplicate(field) from None
    session.refresh(obj)


# Trucks

def get_truck(session: Session, company_id: int, truck_id: int) -> Truck:
    truck = repository.get_truck(session, company_id, truck_id)
    if truck is None:
        raise AppError("NOT_FOUND", 404)
    return truck


def create_truck(session: Session, company_id: int, data: TruckCreate) -> Truck:
    if repository.plate_taken(session, company_id, data.plate_number, None):
        raise _duplicate("plate_number")
    truck = Truck(company_id=company_id, **data.model_dump())
    session.add(truck)
    _commit(session, truck, "plate_number")
    return truck


def update_truck(session: Session, company_id: int, truck_id: int, data: TruckUpdate) -> Truck:
    truck = get_truck(session, company_id, truck_id)
    changes = data.model_dump(exclude_unset=True)
    plate = changes.get("plate_number")
    if plate and repository.plate_taken(session, company_id, plate, truck.id):
        raise _duplicate("plate_number")
    for name, value in changes.items():
        setattr(truck, name, value)
    _commit(session, truck, "plate_number")
    return truck


def list_trucks(session: Session, company_id: int, q: str | None,
                params: PageParams) -> tuple[list[Truck], int]:
    return repository.list_trucks(session, company_id, q, params)


# Drivers

def get_driver(session: Session, company_id: int, driver_id: int) -> Driver:
    driver = repository.get_driver(session, company_id, driver_id)
    if driver is None:
        raise AppError("NOT_FOUND", 404)
    return driver


def create_driver(session: Session, company_id: int, data: DriverCreate) -> Driver:
    if repository.licence_taken(session, company_id, data.licence_number, None):
        raise _duplicate("licence_number")
    driver = Driver(company_id=company_id, **data.model_dump())
    session.add(driver)
    _commit(session, driver, "licence_number")
    return driver


def update_driver(session: Session, company_id: int, driver_id: int,
                  data: DriverUpdate) -> Driver:
    driver = get_driver(session, company_id, driver_id)
    changes = data.model_dump(exclude_unset=True)
    licence = changes.get("licence_number")
    if licence and repository.licence_taken(session, company_id, licence, driver.id):
        raise _duplicate("licence_number")
    for name, value in changes.items():
        setattr(driver, name, value)
    _commit(session, driver, "licence_number")
    return driver


def list_drivers(session: Session, company_id: int, q: str | None,
                 params: PageParams) -> tuple[list[Driver], int]:
    return repository.list_drivers(session, company_id, q, params)
