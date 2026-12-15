"""US-01: trucks and drivers with their document expiry dates."""

from sqlalchemy import select

from app.fleet.models import Driver, Truck
from tests.conftest import auth

TRUCKS = "/api/v1/trucks"
DRIVERS = "/api/v1/drivers"

TRUCK = {
    "plate_number": "DHA-11-2233",
    "registration_expiry": "2027-03-01",
    "insurance_expiry": "2027-02-01",
}
DRIVER = {
    "full_name": "Rahim Ahmed",
    "phone": "+8801711000001",
    "email": "rahim@example.com",
    "language": "en",
    "licence_number": "DK-0042317",
    "licence_expiry": "2027-08-31",
}


def _fields(response) -> list[str]:
    return [item["field"] for item in response.json()["details"]["fields"]]


def test_create_truck_returns_201_in_callers_company(client, tenant):
    """QA-01: 201; truck company is the caller's."""
    response = client.post(TRUCKS, json=TRUCK, headers=auth(tenant.manager))

    assert response.status_code == 201
    body = response.json()
    assert body["company_id"] == tenant.company.id
    assert body["plate_number"] == "DHA-11-2233"
    assert body["registration_expiry"] == "2027-03-01"
    assert body["insurance_expiry"] == "2027-02-01"


def test_create_truck_with_existing_plate_returns_409(client, tenant, factory):
    """QA-02: 409 DUPLICATE naming plate_number."""
    factory.truck(tenant.company, plate_number="DHA-11-2233")

    response = client.post(TRUCKS, json=TRUCK, headers=auth(tenant.manager))

    assert response.status_code == 409
    assert response.json()["code"] == "DUPLICATE"
    assert response.json()["details"]["field"] == "plate_number"
    assert "plate_number" in response.json()["message"]


def test_create_driver_without_licence_expiry_returns_422_naming_field(client, tenant):
    """QA-03: 422; details.fields contains licence_expiry."""
    body = {k: v for k, v in DRIVER.items() if k != "licence_expiry"}

    response = client.post(DRIVERS, json=body, headers=auth(tenant.manager))

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert _fields(response) == ["licence_expiry"]


def test_search_drivers_by_bangla_name(client, tenant, factory):
    """QA-04: Bangla query returns the driver; name unchanged."""
    karim = factory.driver(tenant.company, full_name="করিম উদ্দিন", language="bn")
    factory.driver(tenant.company, full_name="রহিম আলী")

    response = client.get(DRIVERS, params={"q": "করিম"}, headers=auth(tenant.manager))

    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["id"] for item in items] == [karim.id]
    assert items[0]["full_name"] == "করিম উদ্দিন"


def test_hr_officer_can_list_but_not_create_drivers(client, tenant):
    """QA-05: list 200; create 403."""
    listed = client.get(DRIVERS, headers=auth(tenant.hr))
    created = client.post(DRIVERS, json=DRIVER, headers=auth(tenant.hr))

    assert listed.status_code == 200
    assert created.status_code == 403
    assert created.json()["code"] == "FORBIDDEN"


def test_same_plate_allowed_in_other_company(client, tenant, other_tenant, factory):
    """QA-41: the same plate may exist in another company."""
    factory.truck(other_tenant.company, plate_number="DHA-11-2233")

    response = client.post(TRUCKS, json=TRUCK, headers=auth(tenant.manager))

    assert response.status_code == 201


def test_create_driver_with_existing_licence_number_returns_409(client, tenant, factory):
    """QA-42: 409 DUPLICATE naming licence_number."""
    factory.driver(tenant.company, licence_number="DK-0042317")

    response = client.post(DRIVERS, json=DRIVER, headers=auth(tenant.manager))

    assert response.status_code == 409
    assert response.json()["code"] == "DUPLICATE"
    assert response.json()["details"]["field"] == "licence_number"


def test_create_driver_with_unknown_language_returns_422(client, tenant):
    """QA-43: 422 naming language."""
    response = client.post(DRIVERS, json=DRIVER | {"language": "fr"}, headers=auth(tenant.manager))

    assert response.status_code == 422
    assert _fields(response) == ["language"]


def test_update_other_company_truck_returns_404(client, tenant, other_tenant, factory, db):
    """QA-44: 404; truck unchanged."""
    truck = factory.truck(other_tenant.company, plate_number="CTG-99-0001")

    response = client.patch(f"{TRUCKS}/{truck.id}", json={"plate_number": "HIJACKED"},
                            headers=auth(tenant.manager))

    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"
    db.expire_all()
    assert db.get(Truck, truck.id).plate_number == "CTG-99-0001"


def test_search_trucks_by_plate(client, tenant, factory):
    """QA-45: matching truck only."""
    match = factory.truck(tenant.company, plate_number="DHA-11-2233")
    factory.truck(tenant.company, plate_number="CTG-22-4455")

    response = client.get(TRUCKS, params={"q": "dha-11"}, headers=auth(tenant.manager))

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["items"]] == [match.id]


def test_company_id_in_body_is_ignored(client, tenant, other_tenant, db):
    """QA-59: record saved in the caller's company."""
    body = DRIVER | {"company_id": other_tenant.company.id}

    response = client.post(DRIVERS, json=body, headers=auth(tenant.manager))

    assert response.status_code == 201
    assert response.json()["company_id"] == tenant.company.id
    saved = db.scalar(select(Driver).where(Driver.licence_number == DRIVER["licence_number"]))
    assert saved.company_id == tenant.company.id


def test_list_with_bad_sort_or_page_size_returns_422(client, tenant):
    """QA-61: 422 naming sort or page_size."""
    bad_sort = client.get(TRUCKS, params={"sort": "password"}, headers=auth(tenant.manager))
    too_big = client.get(TRUCKS, params={"page_size": 101}, headers=auth(tenant.manager))

    assert bad_sort.status_code == 422
    assert _fields(bad_sort) == ["sort"]
    assert too_big.status_code == 422
    assert _fields(too_big) == ["page_size"]
