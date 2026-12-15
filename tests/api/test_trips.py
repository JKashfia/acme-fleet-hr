"""US-02: assign or cancel a trip, blocked when a document is not valid on the planned date."""

from datetime import date

from sqlalchemy import func, select

from app.trips.models import Trip
from tests.conftest import auth

TRIPS = "/api/v1/trips"


def _trip_body(truck, driver, planned: str = "2026-12-20") -> dict:
    return {"truck_id": truck.id, "driver_id": driver.id, "origin": "Dhaka",
            "destination": "Chattogram", "planned_date": planned}


def _trip_count(db) -> int:
    return db.scalar(select(func.count()).select_from(Trip))


def test_assign_trip_with_valid_documents_returns_201(client, tenant, factory):
    """QA-06: 201; status assigned."""
    truck = factory.truck(tenant.company, registration_expiry=date(2026, 12, 21),
                          insurance_expiry=date(2026, 12, 21))
    driver = factory.driver(tenant.company, licence_expiry=date(2026, 12, 21))

    response = client.post(TRIPS, json=_trip_body(truck, driver), headers=auth(tenant.manager))

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "assigned"
    assert body["planned_date"] == "2026-12-20"
    assert body["company_id"] == tenant.company.id
    assert body["created_at"] == "2026-12-14T10:00:00+06:00"


def test_assign_blocked_when_insurance_expires_on_planned_date(client, tenant, factory, db):
    """QA-07: 422 TRIP_BLOCKED; INSURANCE_EXPIRED 2026-12-20; no trip row."""
    truck = factory.truck(tenant.company, insurance_expiry=date(2026, 12, 20))
    driver = factory.driver(tenant.company)

    response = client.post(TRIPS, json=_trip_body(truck, driver), headers=auth(tenant.manager))

    assert response.status_code == 422
    assert response.json()["code"] == "TRIP_BLOCKED"
    assert response.json()["details"]["failures"] == [{
        "document": "truck_insurance", "expiry_date": "2026-12-20", "code": "INSURANCE_EXPIRED"}]
    assert _trip_count(db) == 0


def test_assign_blocked_lists_every_failing_document(client, tenant, factory, db):
    """QA-08: both LICENCE_EXPIRED and REGISTRATION_EXPIRED listed."""
    truck = factory.truck(tenant.company, registration_expiry=date(2026, 12, 18))
    driver = factory.driver(tenant.company, licence_expiry=date(2026, 12, 1))

    response = client.post(TRIPS, json=_trip_body(truck, driver, "2026-12-19"),
                           headers=auth(tenant.manager))

    assert response.status_code == 422
    failures = response.json()["details"]["failures"]
    assert [f["code"] for f in failures] == ["LICENCE_EXPIRED", "REGISTRATION_EXPIRED"]
    assert [f["expiry_date"] for f in failures] == ["2026-12-01", "2026-12-18"]
    assert _trip_count(db) == 0


def test_assign_trip_in_past_returns_422(client, tenant, factory, db):
    """QA-09: 422 PLANNED_DATE_IN_PAST naming planned_date."""
    truck, driver = factory.truck(tenant.company), factory.driver(tenant.company)

    response = client.post(TRIPS, json=_trip_body(truck, driver, "2026-12-13"),
                           headers=auth(tenant.manager))

    assert response.status_code == 422
    assert response.json()["code"] == "PLANNED_DATE_IN_PAST"
    assert [f["field"] for f in response.json()["details"]["fields"]] == ["planned_date"]
    assert _trip_count(db) == 0
    # Today itself is allowed.
    today = client.post(TRIPS, json=_trip_body(truck, driver, "2026-12-14"),
                        headers=auth(tenant.manager))
    assert today.status_code == 201


def test_cancel_assigned_trip_and_refuse_started_trip(client, tenant, factory):
    """QA-10: assigned becomes cancelled; started answers 409."""
    assigned = factory.trip(tenant.company, status="assigned")
    started = factory.trip(tenant.company, status="started")

    first = client.post(f"{TRIPS}/{assigned.id}/cancel", headers=auth(tenant.manager))
    second = client.post(f"{TRIPS}/{started.id}/cancel", headers=auth(tenant.manager))

    assert first.status_code == 200
    assert first.json()["status"] == "cancelled"
    assert first.json()["cancelled_at"] == "2026-12-14T10:00:00+06:00"
    assert second.status_code == 409
    assert second.json()["code"] == "TRIP_INVALID_STATE"
    assert second.json()["details"] == {"status": "started", "target": "cancelled"}


def test_assign_with_other_company_truck_returns_404_naming_truck_id(
        client, tenant, other_tenant, factory, db):
    """QA-46: 404 naming truck_id; no trip."""
    foreign_truck = factory.truck(other_tenant.company)
    driver = factory.driver(tenant.company)

    response = client.post(TRIPS, json=_trip_body(foreign_truck, driver),
                           headers=auth(tenant.manager))

    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"
    assert response.json()["details"] == {"field": "truck_id"}
    assert _trip_count(db) == 0


def test_trip_list_filters_by_status_driver_and_dates(client, tenant, other_tenant, factory):
    """QA-47: only matching trips."""
    karim, rahim = factory.driver(tenant.company), factory.driver(tenant.company)
    wanted = factory.trip(tenant.company, driver=karim, planned_date=date(2026, 12, 20))
    factory.trip(tenant.company, driver=karim, planned_date=date(2026, 12, 28))
    factory.trip(tenant.company, driver=karim, planned_date=date(2026, 12, 21), status="cancelled")
    factory.trip(tenant.company, driver=rahim, planned_date=date(2026, 12, 20))
    factory.trip(other_tenant.company, planned_date=date(2026, 12, 20))

    response = client.get(TRIPS, headers=auth(tenant.manager), params={
        "status": "assigned", "driver_id": karim.id,
        "planned_from": "2026-12-15", "planned_to": "2026-12-25"})

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["items"]] == [wanted.id]
    assert response.json()["total"] == 1


def test_cancel_other_company_trip_returns_404(client, tenant, other_tenant, factory, db):
    """QA-48: 404."""
    trip = factory.trip(other_tenant.company)

    response = client.post(f"{TRIPS}/{trip.id}/cancel", headers=auth(tenant.manager))

    assert response.status_code == 404
    db.expire_all()
    assert db.get(Trip, trip.id).status == "assigned"
