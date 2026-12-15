"""DoD-10: the seed command loads usable sample data (FR-30)."""

from sqlalchemy import func, select

from app.auth.models import Company
from app.fleet.models import Driver, Truck
from app.hr.models import LetterRule, LetterTemplate
from app.seed import seed
from app.trips.models import Trip
from tests.conftest import NOW

SEED_PASSWORD = "seed-test-password"


def _count(db, model, *where) -> int:
    return db.scalar(select(func.count()).select_from(model).where(*where))


def test_seed_creates_companies_users_and_sample_data(client, db):
    """QA-95: 3 companies, each role can log in, sample trips, templates and rules exist."""
    logins = seed(db, SEED_PASSWORD, NOW)

    assert _count(db, Company) == 3
    assert (_count(db, Truck), _count(db, Driver)) == (80, 110)
    for status in ("assigned", "started", "completed", "cancelled"):
        assert _count(db, Trip, Trip.status == status) == 6
    assert _count(db, LetterTemplate) == 6
    assert _count(db, LetterRule, LetterRule.active.is_(True)) == 6
    assert _count(db, Driver, Driver.language == "bn") > 0
    assert _count(db, Driver, Driver.licence_expiry < NOW.date()) > 0

    assert {login.role for login in logins} == {"fleet_manager", "hr_officer", "driver"}
    for login in logins:
        path = "/mobile/v1/auth/login" if login.role == "driver" else "/api/v1/auth/login"
        response = client.post(path, json={"username": login.username,
                                           "password": SEED_PASSWORD})
        assert response.status_code == 200, login.username

    hr = next(login for login in logins if login.role == "hr_officer")
    token = client.post("/api/v1/auth/login", json={
        "username": hr.username, "password": SEED_PASSWORD}).json()["access_token"]
    run = client.post("/api/v1/hr/rules/run", headers={"Authorization": f"Bearer {token}"})
    assert run.status_code == 200
    assert run.json()["letter_ids"], "the seeded rules should queue at least one letter"

    assert seed(db, SEED_PASSWORD, NOW) == []  # running again adds nothing
    assert _count(db, Company) == 3
