"""US-05: every route checks the token, the role and the company."""

import re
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



def _call_every_route(client, app, headers, select_path):
    """Call every documented route whose path matches, with ids filled in.

    The routes come from the OpenAPI document, which lists every route of the app.
    """
    results = []
    for path, operations in app.openapi()["paths"].items():
        if not select_path(path) or path.endswith("/auth/login"):
            continue
        url = re.sub(r"\{[^}]+\}", "1", path)
        for method in operations:
            response = client.request(method.upper(), url, headers=headers, json={})
            results.append((f"{method.upper()} {path}", response.status_code))
    return results


def test_driver_routes_are_under_mobile_v1(client, app, tenant):
    """QA-97: driver routes start with /mobile/v1; no /mobile/v1 route accepts a staff token."""
    paths = list(app.openapi()["paths"])

    driver_on_staff = _call_every_route(
        client, app, auth(tenant.driver_user), lambda path: not path.startswith("/mobile/v1/"))
    staff_on_mobile = _call_every_route(
        client, app, auth(tenant.manager), lambda path: path.startswith("/mobile/v1/"))

    assert all(path.startswith(("/api/v1/", "/mobile/v1/")) for path in paths), paths
    assert len(driver_on_staff) >= 10 and len(staff_on_mobile) == 3
    assert all(status == 403 for _, status in driver_on_staff), driver_on_staff
    assert all(status == 403 for _, status in staff_on_mobile), staff_on_mobile
