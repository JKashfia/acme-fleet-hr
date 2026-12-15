"""Database access for trucks and drivers. Every function takes company_id (D-09)."""

from typing import Any

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.core.pagination import PageParams, paginate
from app.fleet.models import Driver, Truck

TRUCK_SORTS = {
    "id": Truck.id,
    "plate_number": Truck.plate_number,
    "registration_expiry": Truck.registration_expiry,
    "insurance_expiry": Truck.insurance_expiry,
}
DRIVER_SORTS = {
    "id": Driver.id,
    "full_name": Driver.full_name,
    "licence_number": Driver.licence_number,
    "licence_expiry": Driver.licence_expiry,
}


def get_truck(session: Session, company_id: int, truck_id: int) -> Truck | None:
    return session.scalar(
        select(Truck).where(Truck.id == truck_id, Truck.company_id == company_id))


def get_driver(session: Session, company_id: int, driver_id: int) -> Driver | None:
    return session.scalar(
        select(Driver).where(Driver.id == driver_id, Driver.company_id == company_id))


def plate_taken(session: Session, company_id: int, plate: str, except_id: int | None) -> bool:
    query = select(Truck.id).where(Truck.company_id == company_id, Truck.plate_number == plate)
    if except_id is not None:
        query = query.where(Truck.id != except_id)
    return session.scalar(query) is not None


def licence_taken(session: Session, company_id: int, licence: str, except_id: int | None) -> bool:
    query = select(Driver.id).where(
        Driver.company_id == company_id, Driver.licence_number == licence)
    if except_id is not None:
        query = query.where(Driver.id != except_id)
    return session.scalar(query) is not None


def _search(query: Select[Any], column: Any, q: str | None) -> Select[Any]:
    """Case-insensitive for English; Bangla has no case, so it matches as stored (SRS-LST-03)."""
    if q and q.strip():
        query = query.where(column.icontains(q.strip(), autoescape=True))
    return query


def list_trucks(session: Session, company_id: int, q: str | None,
                params: PageParams) -> tuple[list[Truck], int]:
    query = _search(select(Truck).where(Truck.company_id == company_id), Truck.plate_number, q)
    return paginate(session, query, params, TRUCK_SORTS, "plate_number", Truck.id)


def list_drivers(session: Session, company_id: int, q: str | None,
                 params: PageParams) -> tuple[list[Driver], int]:
    query = _search(select(Driver).where(Driver.company_id == company_id), Driver.full_name, q)
    return paginate(session, query, params, DRIVER_SORTS, "full_name", Driver.id)
