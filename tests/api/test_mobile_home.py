"""US-03: the driver's profile, document status and trips in one call."""

from datetime import UTC, date, datetime

from tests.conftest import PASSWORD, auth

ME = "/mobile/v1/me"


def test_mobile_me_returns_profile_documents_and_trips(client, tenant, factory):
    """QA-11: one response with profile, licence, trips with truck documents, server date."""
    truck = factory.truck(tenant.company, plate_number="DHA-11-2233",
                          registration_expiry=date(2027, 3, 1),
                          insurance_expiry=date(2026, 12, 14))
    assigned = factory.trip(tenant.company, truck=truck, driver=tenant.driver)
    started = factory.trip(tenant.company, driver=tenant.driver, status="started",
                           started_at=datetime(2026, 12, 14, 2, 0, tzinfo=UTC))
    factory.trip(tenant.company, driver=tenant.driver, status="completed")

    response = client.get(ME, headers=auth(tenant.driver_user))

    assert response.status_code == 200
    body = response.json()
    assert body["driver"]["id"] == tenant.driver.id
    assert body["driver"]["full_name"] == "Abdul Karim"
    assert body["licence"] == {"expiry_date": "2027-06-30", "valid_today": True,
                               "days_to_expiry": 198}
    assert body["server_date_dhaka"] == "2026-12-14"
    assert [trip["id"] for trip in body["trips"]] == [assigned.id, started.id]
    first = body["trips"][0]["truck"]
    assert first["plate_number"] == "DHA-11-2233"
    assert first["registration"] == {"expiry_date": "2027-03-01", "valid_today": True,
                                     "days_to_expiry": 77}
    assert first["insurance"]["valid_today"] is False
    assert body["trips"][1]["started_at"] == "2026-12-14T08:00:00+06:00"


def test_mobile_me_licence_expiring_today_is_not_valid(client, factory, tenant, db):
    """QA-12: valid_today false; days_to_expiry 0."""
    tenant.driver.licence_expiry = date(2026, 12, 14)
    db.commit()

    response = client.get(ME, headers=auth(tenant.driver_user))

    assert response.json()["licence"] == {"expiry_date": "2026-12-14", "valid_today": False,
                                          "days_to_expiry": 0}


def test_mobile_me_uses_dhaka_date_after_midnight(client, tenant, clock):
    """QA-13: server_date_dhaka 2026-12-15 at 18:30 UTC on 2026-12-14."""
    clock.moment = datetime(2026, 12, 14, 18, 30, tzinfo=UTC)

    response = client.get(ME, headers=auth(tenant.driver_user, now=clock.moment))

    assert response.json()["server_date_dhaka"] == "2026-12-15"


def test_mobile_me_shows_only_own_trips(client, tenant, factory):
    """QA-14: no other driver's trips."""
    mine = factory.trip(tenant.company, driver=tenant.driver)
    colleague = factory.driver(tenant.company)
    factory.trip(tenant.company, driver=colleague)

    response = client.get(ME, headers=auth(tenant.driver_user))

    assert [trip["id"] for trip in response.json()["trips"]] == [mine.id]


def test_mobile_me_without_token_returns_401(client):
    """QA-15: 401 AUTH_REQUIRED."""
    response = client.get(ME)

    assert response.status_code == 401
    assert response.json()["code"] == "AUTH_REQUIRED"


def test_mobile_me_with_no_trips_returns_empty_list(client, tenant):
    """QA-49: trips is empty; 200."""
    response = client.get(ME, headers=auth(tenant.driver_user))

    assert response.status_code == 200
    assert response.json()["trips"] == []


def test_driver_login_returns_driver_id_and_language(client, tenant):
    """SRS-AUTH-02: driver login also returns driver_id and language."""
    response = client.post("/mobile/v1/auth/login",
                           json={"username": tenant.driver_user.username, "password": PASSWORD})

    assert response.status_code == 200
    body = response.json()
    assert (body["role"], body["driver_id"], body["language"]) == (
        "driver", tenant.driver.id, "bn")
    staff = client.post("/mobile/v1/auth/login",
                        json={"username": tenant.manager.username, "password": PASSWORD})
    assert staff.status_code == 401
