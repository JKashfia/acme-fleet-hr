"""US-05: every route checks the token, the role and the company."""

from datetime import timedelta

from tests.conftest import NOW, auth

TRUCKS = "/api/v1/trucks"


def test_other_company_truck_returns_404(client, tenant, other_tenant, factory):
    """QA-23: 404 NOT_FOUND."""
    truck = factory.truck(other_tenant.company)

    response = client.get(f"{TRUCKS}/{truck.id}", headers=auth(tenant.manager))

    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"


def test_truck_list_is_paged_and_company_scoped(client, tenant, other_tenant, factory):
    """QA-24: 5 items, total 25, none from company B."""
    for n in range(25):
        factory.truck(tenant.company, plate_number=f"DHA-{n:02d}")
    for n in range(3):
        factory.truck(other_tenant.company, plate_number=f"CTG-{n:02d}")

    response = client.get(TRUCKS, params={"page": 2, "page_size": 5, "sort": "-plate_number"},
                          headers=auth(tenant.manager))

    assert response.status_code == 200
    body = response.json()
    assert (body["page"], body["page_size"], body["total"]) == (2, 5, 25)
    assert [item["plate_number"] for item in body["items"]] == [
        "DHA-19", "DHA-18", "DHA-17", "DHA-16", "DHA-15"]
    assert all(item["company_id"] == tenant.company.id for item in body["items"])


def test_driver_token_on_staff_route_returns_403(client, tenant):
    """QA-25: 403 FORBIDDEN."""
    response = client.get(TRUCKS, headers=auth(tenant.driver_user))

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"


def test_expired_token_returns_401(client, tenant):
    """QA-57: 401 AUTH_REQUIRED."""
    # Issued 12 hours and 1 second before the test clock, so it expired a second ago.
    expired = auth(tenant.manager, now=NOW - timedelta(hours=12, seconds=1))
    missing = client.get(TRUCKS)
    garbled = client.get(TRUCKS, headers={"Authorization": "Bearer not-a-token"})

    response = client.get(TRUCKS, headers=expired)

    for result in (response, missing, garbled):
        assert result.status_code == 401
        assert result.json()["code"] == "AUTH_REQUIRED"
