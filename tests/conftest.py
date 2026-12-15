"""Shared test fixtures.

Every test gets:
- a fresh SQLite database built by the Alembic migration (copied from a
  template migrated once per run, so each test starts empty and fast);
- a clock fixed at Monday 2026-12-14 10:00 Dhaka (04:00 UTC);
- a fake mail sender that keeps letters in memory;
- factories for companies, users, trucks, drivers and trips, and a login
  token helper for each role.
"""

import os
import shutil
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

# Settings for tests; set before the app reads them.
os.environ["JWT_SECRET"] = "test-secret-not-used-outside-tests-0123456789"
os.environ["JWT_EXPIRES_MINUTES"] = "720"
os.environ["MAIL_FAIL_MODE"] = ""
os.environ["LOG_LEVEL"] = "WARNING"

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402

from app.auth.models import Company, User  # noqa: E402
from app.core.clock import FixedClock, get_clock  # noqa: E402
from app.core.database import get_session, make_engine  # noqa: E402
from app.core.security import TokenClaims, create_token, hash_password  # noqa: E402
from app.fleet.models import Driver, Truck  # noqa: E402
from app.main import create_app  # noqa: E402
from app.trips.models import Trip  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

# "Today" in every test: Monday 2026-12-14, 10:00 in Dhaka.
NOW = datetime(2026, 12, 14, 4, 0, tzinfo=UTC)
TODAY = date(2026, 12, 14)
PASSWORD = "test-password"
# One hash for every test user: hashing is slow on purpose, so do it once.
PASSWORD_HASH = hash_password(PASSWORD)


def _migrate(url: str) -> None:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "alembic"))
    config.set_main_option("sqlalchemy.url", url)
    config.attributes["configure_logger"] = False
    command.upgrade(config, "head")


@pytest.fixture(scope="session")
def template_db(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A database migrated once per test run; each test gets a copy."""
    path = tmp_path_factory.mktemp("template") / "template.db"
    _migrate(f"sqlite:///{path.as_posix()}")
    return path


@pytest.fixture
def engine(template_db: Path, tmp_path: Path):
    path = tmp_path / "test.db"
    shutil.copyfile(template_db, path)
    engine = make_engine(f"sqlite:///{path.as_posix()}")
    yield engine
    engine.dispose()


@pytest.fixture
def session_factory(engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)


@pytest.fixture
def db(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    """A session for arranging data and checking results directly in the database."""
    with session_factory() as session:
        yield session


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock(NOW)


@dataclass
class SentMail:
    to: str
    subject: str
    body: str


@dataclass
class FakeMailSender:
    """Keeps sent letters in memory; set fail=True to make every send fail."""

    sent: list[SentMail] = field(default_factory=list)
    fail: bool = False

    def send(self, to: str, subject: str, body: str) -> None:
        if self.fail:
            raise OSError("fake mail failure")
        self.sent.append(SentMail(to, subject, body))


@pytest.fixture
def mail() -> FakeMailSender:
    return FakeMailSender()


@pytest.fixture
def app(session_factory: sessionmaker[Session], clock: FixedClock, mail: FakeMailSender):
    application = create_app()

    def _session() -> Iterator[Session]:
        with session_factory() as session:
            yield session

    application.dependency_overrides[get_session] = _session
    application.dependency_overrides[get_clock] = lambda: clock
    try:
        from app.hr.mail import get_mail_sender
    except ImportError:  # the HR outbox is added in a later step
        pass
    else:
        application.dependency_overrides[get_mail_sender] = lambda: mail
    return application


@pytest.fixture
def client(app) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def client_no_raise(app) -> Iterator[TestClient]:
    """A client that returns 500 responses instead of raising, to check the error body."""
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


class Factory:
    """Creates records with sensible defaults; every value can be overridden."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self._counter = 0

    def _next(self) -> int:
        self._counter += 1
        return self._counter

    def _save(self, obj: Any) -> Any:
        self.session.add(obj)
        self.session.commit()
        return obj

    def company(self, name: str | None = None) -> Company:
        return self._save(Company(name=name or f"Company {self._next()}"))

    def driver(self, company: Company, **values: Any) -> Driver:
        n = self._next()
        data = {
            "full_name": f"Driver {n}",
            "phone": f"+8801700000{n:03d}",
            "email": f"driver{n}@example.com",
            "language": "en",
            "licence_number": f"DL-{n:05d}",
            "licence_expiry": date(2027, 6, 30),
        } | values
        return self._save(Driver(company_id=company.id, **data))

    def truck(self, company: Company, **values: Any) -> Truck:
        n = self._next()
        data = {
            "plate_number": f"DHAKA-METRO-TA-{n:04d}",
            "registration_expiry": date(2027, 6, 30),
            "insurance_expiry": date(2027, 6, 30),
        } | values
        return self._save(Truck(company_id=company.id, **data))

    def user(self, company: Company, role: str, driver: Driver | None = None,
             username: str | None = None) -> User:
        if role == "driver" and driver is None:
            driver = self.driver(company)
        return self._save(User(
            company_id=company.id,
            username=username or f"{role}{self._next()}",
            password_hash=PASSWORD_HASH,
            role=role,
            driver_id=driver.id if driver else None,
        ))

    def trip(self, company: Company, truck: Truck | None = None, driver: Driver | None = None,
             **values: Any) -> Trip:
        data = {
            "origin": "Dhaka",
            "destination": "Chattogram",
            "planned_date": TODAY,
            "status": "assigned",
            "created_at": NOW,
        } | values
        return self._save(Trip(
            company_id=company.id,
            truck_id=(truck or self.truck(company)).id,
            driver_id=(driver or self.driver(company)).id,
            **data,
        ))


@pytest.fixture
def factory(db: Session) -> Factory:
    return Factory(db)


def token_for(user: User, now: datetime = NOW) -> str:
    return create_token(TokenClaims(user.id, user.role, user.company_id), now)


def auth(user: User, now: datetime = NOW) -> dict[str, str]:
    """Authorization header for a user."""
    return {"Authorization": f"Bearer {token_for(user, now)}"}


@dataclass
class Tenant:
    """One company with a user for every role, for most API tests."""

    company: Company
    manager: User
    hr: User
    driver_user: User
    driver: Driver


@pytest.fixture
def tenant(factory: Factory, db: Session) -> Tenant:
    company = factory.company("Acme Logistics")
    driver = factory.driver(company, full_name="Abdul Karim", language="bn")
    return Tenant(
        company=company,
        manager=factory.user(company, "fleet_manager"),
        hr=factory.user(company, "hr_officer"),
        driver_user=factory.user(company, "driver", driver=driver),
        driver=driver,
    )


@pytest.fixture
def other_tenant(factory: Factory) -> Tenant:
    """A second company, to check that records never cross companies."""
    company = factory.company("Other Transport")
    driver = factory.driver(company, full_name="Other Driver")
    return Tenant(
        company=company,
        manager=factory.user(company, "fleet_manager"),
        hr=factory.user(company, "hr_officer"),
        driver_user=factory.user(company, "driver", driver=driver),
        driver=driver,
    )
