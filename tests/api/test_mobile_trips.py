"""US-04: start and complete a trip safely on retry, with refusals in the driver's language."""

from datetime import UTC, date, datetime

from sqlalchemy import func, select, text

from app.core.i18n import MESSAGES
from app.trips.models import BlockedStartEvent, Trip
from tests.conftest import auth


def _start(client, trip, user, key: str | None):
    headers = auth(user) | ({"Idempotency-Key": key} if key else {})
    return client.post(f"/mobile/v1/trips/{trip.id}/start", headers=headers)


def _complete(client, trip, user, key: str):
    return client.post(f"/mobile/v1/trips/{trip.id}/complete",
                       headers=auth(user) | {"Idempotency-Key": key})


def _status(db, trip) -> str:
    db.expire_all()
    return db.get(Trip, trip.id).status


def _blocked_starts(db) -> int:
    return db.scalar(select(func.count()).select_from(BlockedStartEvent))


def test_driver_starts_assigned_trip(client, tenant, factory, db):
    """QA-16: 200; status started."""
    trip = factory.trip(tenant.company, driver=tenant.driver)

    response = _start(client, trip, tenant.driver_user, "K1")

    assert response.status_code == 200
    assert response.json()["status"] == "started"
    assert response.json()["started_at"] == "2026-12-14T10:00:00+06:00"
    assert "Idempotent-Replayed" not in response.headers
    assert _status(db, trip) == "started"


def test_start_retry_with_same_key_replays_response(client, tenant, factory, clock, db):
    """QA-17: same body; Idempotent-Replayed true; one start."""
    trip = factory.trip(tenant.company, driver=tenant.driver)
    first = _start(client, trip, tenant.driver_user, "K1")
    clock.moment = datetime(2026, 12, 14, 4, 5, tzinfo=UTC)  # the retry comes 5 minutes later

    retry = _start(client, trip, tenant.driver_user, "K1")

    assert retry.status_code == 200
    assert retry.json() == first.json()
    assert retry.headers["Idempotent-Replayed"] == "true"
    db.expire_all()
    assert db.get(Trip, trip.id).started_at == datetime(2026, 12, 14, 4, 0, tzinfo=UTC)


def test_blocked_start_message_in_bangla_and_counted_once(client, tenant, factory, db):
    """QA-18: same 422 twice; Bangla message; one blocked-start event."""
    tenant.driver.licence_expiry = date(2026, 12, 14)
    db.commit()
    trip = factory.trip(tenant.company, driver=tenant.driver)

    first = _start(client, trip, tenant.driver_user, "K2")
    retry = _start(client, trip, tenant.driver_user, "K2")

    assert first.status_code == retry.status_code == 422
    assert first.json() == retry.json()
    assert first.json()["code"] == "TRIP_BLOCKED"
    assert first.json()["message"] == MESSAGES["TRIP_BLOCKED"]["bn"]
    assert first.json()["details"]["failures"][0]["code"] == "LICENCE_EXPIRED"
    assert retry.headers["Idempotent-Replayed"] == "true"
    assert _blocked_starts(db) == 1
    assert _status(db, trip) == "assigned"


def test_same_key_with_different_request_returns_409(client, tenant, factory, db):
    """QA-19: 409 IDEMPOTENCY_KEY_REUSED; trip unchanged."""
    trip = factory.trip(tenant.company, driver=tenant.driver)
    _start(client, trip, tenant.driver_user, "K1")

    response = _complete(client, trip, tenant.driver_user, "K1")

    assert response.status_code == 409
    assert response.json()["code"] == "IDEMPOTENCY_KEY_REUSED"
    assert _status(db, trip) == "started"


def test_driver_completes_started_trip(client, tenant, factory, db):
    """QA-20: 200; status completed."""
    trip = factory.trip(tenant.company, driver=tenant.driver, status="started",
                        started_at=datetime(2026, 12, 14, 2, 0, tzinfo=UTC))

    response = _complete(client, trip, tenant.driver_user, "K3")

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["completed_at"] == "2026-12-14T10:00:00+06:00"
    assert _status(db, trip) == "completed"


def test_start_without_idempotency_key_returns_400(client, tenant, factory, db):
    """QA-50: 400 IDEMPOTENCY_KEY_REQUIRED; trip unchanged."""
    trip = factory.trip(tenant.company, driver=tenant.driver)

    response = _start(client, trip, tenant.driver_user, None)

    assert response.status_code == 400
    assert response.json()["code"] == "IDEMPOTENCY_KEY_REQUIRED"
    assert _status(db, trip) == "assigned"


def test_start_when_driver_busy_returns_409(client, tenant, factory):
    """QA-51: 409 DRIVER_BUSY."""
    factory.trip(tenant.company, driver=tenant.driver, status="started")
    trip = factory.trip(tenant.company, driver=tenant.driver)

    response = _start(client, trip, tenant.driver_user, "K1")

    assert response.status_code == 409
    assert response.json()["code"] == "DRIVER_BUSY"


def test_start_when_truck_busy_returns_409(client, tenant, factory):
    """QA-52: 409 TRUCK_BUSY."""
    truck = factory.truck(tenant.company)
    factory.trip(tenant.company, truck=truck, status="started")
    trip = factory.trip(tenant.company, truck=truck, driver=tenant.driver)

    response = _start(client, trip, tenant.driver_user, "K1")

    assert response.status_code == 409
    assert response.json()["code"] == "TRUCK_BUSY"


def test_start_other_drivers_trip_returns_404(client, tenant, factory, db):
    """QA-53: 404."""
    trip = factory.trip(tenant.company)  # assigned to another driver in the same company

    response = _start(client, trip, tenant.driver_user, "K1")

    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"
    assert _status(db, trip) == "assigned"


def test_complete_assigned_trip_returns_409(client, tenant, factory):
    """QA-54: 409 TRIP_INVALID_STATE."""
    trip = factory.trip(tenant.company, driver=tenant.driver)

    response = _complete(client, trip, tenant.driver_user, "K3")

    assert response.status_code == 409
    assert response.json()["code"] == "TRIP_INVALID_STATE"


def test_start_blocked_when_truck_document_expired_since_assignment(client, tenant, factory,
                                                                     db):
    """QA-55: 422 TRIP_BLOCKED; one blocked-start event."""
    truck = factory.truck(tenant.company, insurance_expiry=date(2026, 12, 13))
    trip = factory.trip(tenant.company, truck=truck, driver=tenant.driver)

    response = _start(client, trip, tenant.driver_user, "K1")

    assert response.status_code == 422
    assert response.json()["details"]["failures"] == [{
        "document": "truck_insurance", "expiry_date": "2026-12-13", "code": "INSURANCE_EXPIRED"}]
    event = db.scalar(select(BlockedStartEvent))
    assert (event.driver_id, event.trip_id, event.failures) == (
        tenant.driver.id, trip.id, ["INSURANCE_EXPIRED"])
    assert _blocked_starts(db) == 1


def test_blocked_start_message_in_english_for_en_driver(client, tenant, factory):
    """QA-56: message in English."""
    driver = factory.driver(tenant.company, language="en", licence_expiry=date(2026, 12, 1))
    user = factory.user(tenant.company, "driver", driver=driver)
    trip = factory.trip(tenant.company, driver=driver)

    response = _start(client, trip, user, "K1")

    assert response.status_code == 422
    assert response.json()["message"] == MESSAGES["TRIP_BLOCKED"]["en"]


def test_timestamps_stored_in_utc_and_returned_in_dhaka_time(client, tenant, factory, clock, db):
    """QA-98: stored as 03:00 UTC; returned as 2026-12-14T09:00:00+06:00."""
    clock.moment = datetime(2026, 12, 14, 3, 0, tzinfo=UTC)
    trip = factory.trip(tenant.company, driver=tenant.driver)

    response = _start(client, trip, tenant.driver_user, "K1")

    assert response.json()["started_at"] == "2026-12-14T09:00:00+06:00"
    stored = db.execute(text("SELECT started_at FROM trips WHERE id = :id"),
                        {"id": trip.id}).scalar()
    assert str(stored).startswith("2026-12-14 03:00:00")
