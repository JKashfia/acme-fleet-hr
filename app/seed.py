"""Invented sample data: python -m app.seed (run after alembic upgrade head).

Three client companies share 80 trucks and 110 drivers. Each company gets a
fleet manager, an HR officer and two driver logins (one Bangla, one English),
drivers with English and Bangla names, some documents expired or about to
expire, trips in every status, bilingual letter templates with active rules,
blocked starts that make a rule match, and one sent and one failed letter.

Every seed user's password is SEED_PASSWORD from .env. Dates are set relative
to today in Dhaka, so expired and expiring documents stay that way. Running the
command again changes nothing.
"""

import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.auth.models import Company, User
from app.core.clock import SystemClock
from app.core.config import get_settings
from app.core.database import get_engine
from app.core.dates import dhaka_date
from app.core.security import hash_password
from app.fleet.models import Driver, Truck
from app.hr.models import Letter, LetterRule, LetterTemplate
from app.trips.models import BlockedStartEvent, Trip

COMPANIES = (  # (name, username prefix, city code, trucks, drivers)
    ("Meghna Traders", "meghna", "DHA", 27, 37),
    ("Padma Foods", "padma", "CTG", 27, 37),
    ("Jamuna Textiles", "jamuna", "KHL", 26, 36),
)
BANGLA_NAMES = (
    "আবদুল করিম", "রহিম উদ্দিন", "জামাল হোসেন", "সালমা খাতুন", "নাসির আহমেদ",
    "কামাল পাশা", "হাবিবুর রহমান", "মোস্তফা কামাল", "শফিকুল ইসলাম", "রফিকুল আলম",
)
ENGLISH_NAMES = (
    "Rahim Ahmed", "Karim Uddin", "Jamal Hossain", "Nasir Khan", "Faruk Hasan",
    "Selim Reza", "Anwar Hossain", "Tariq Islam", "Shamim Ahmed", "Monir Hossain",
)
ROUTES = (("Dhaka", "Chattogram"), ("Dhaka", "Khulna"), ("Chattogram", "Sylhet"),
          ("Khulna", "Rajshahi"), ("Dhaka", "Mymensingh"))

TEMPLATES = {
    "licence-expiry-warning": {
        "subject_en": "Your driving licence expires on {{licence_expiry}}",
        "body_en": "Dear {{driver_name}},\n\nYour driving licence {{licence_number}} expires "
                   "on {{licence_expiry}} ({{fact_value}} days from today). Please renew it "
                   "before then, or you cannot be given trips.\n\n{{company_name}}\n"
                   "{{letter_date}}",
        "subject_bn": "আপনার ড্রাইভিং লাইসেন্সের মেয়াদ শেষ হবে {{licence_expiry}} তারিখে",
        "body_bn": "প্রিয় {{driver_name}},\n\nআপনার ড্রাইভিং লাইসেন্স {{licence_number}}-এর মেয়াদ "
                   "{{licence_expiry}} তারিখে শেষ হবে (আজ থেকে {{fact_value}} দিন)। এর আগে "
                   "নবায়ন করুন, নইলে আপনাকে ট্রিপ দেওয়া যাবে না।\n\n{{company_name}}\n"
                   "{{letter_date}}",
    },
    "blocked-starts-warning": {
        "subject_en": "Warning: {{fact_value}} blocked trip starts",
        "body_en": "Dear {{driver_name}},\n\nYou had {{fact_value}} trip starts refused in the "
                   "last {{window_days}} working days because a document was not valid. "
                   "Please check your documents with the fleet office.\n\n{{company_name}}\n"
                   "{{letter_date}}",
        "subject_bn": "সতর্কতা: {{fact_value}}টি ট্রিপ শুরু আটকে গেছে",
        "body_bn": "প্রিয় {{driver_name}},\n\nগত {{window_days}} কর্মদিবসে কাগজপত্র বৈধ না থাকায় "
                   "আপনার {{fact_value}}টি ট্রিপ শুরু আটকে গেছে। অনুগ্রহ করে ফ্লিট অফিসে "
                   "কাগজপত্র যাচাই করুন।\n\n{{company_name}}\n{{letter_date}}",
    },
}


@dataclass(frozen=True)
class SeedLogin:
    company: str
    role: str
    username: str


def _expiry(index: int, today: date) -> date:
    """Mostly valid for one to three years; every 9th expired, every 7th within 20 days."""
    if index % 9 == 4:
        return today - timedelta(days=10 + index % 20)
    if index % 7 == 3:
        return today + timedelta(days=index % 20)
    return today + timedelta(days=365 + (index * 37) % 730)


def _drivers(session: Session, company: Company, prefix: str, count: int,
             today: date) -> list[Driver]:
    drivers = []
    for n in range(count):
        bangla = n % 2 == 0
        names = BANGLA_NAMES if bangla else ENGLISH_NAMES
        name = names[(n // 2) % len(names)]
        if n >= 2 * len(names):  # keep names distinct within a company
            name = f"{name} {n // (2 * len(names)) + 1}"
        drivers.append(Driver(
            company_id=company.id, full_name=name, phone=f"+88017{company.id:02d}{n:05d}",
            email=f"driver{n + 1}@{prefix}.example", language="bn" if bangla else "en",
            licence_number=f"{prefix.upper()[:3]}-DL-{n + 1:05d}",
            licence_expiry=_expiry(n, today) if n >= 2 else today + timedelta(days=400 + n),
        ))
    session.add_all(drivers)
    session.flush()
    return drivers


def _trucks(session: Session, company: Company, city: str, count: int,
            today: date) -> list[Truck]:
    trucks = [Truck(
        company_id=company.id, plate_number=f"{city}-METRO-TA-{11 + n:02d}-{2233 + n * 7:04d}",
        registration_expiry=_expiry(n + 3, today), insurance_expiry=_expiry(n + 5, today),
    ) for n in range(count)]
    session.add_all(trucks)
    session.flush()
    return trucks


def _trips(session: Session, company: Company, trucks: list[Truck], drivers: list[Driver],
           today: date, now: datetime) -> list[Trip]:
    """Two trips in each status; no driver or truck has two started trips."""
    statuses = ("assigned", "assigned", "started", "started",
                "completed", "completed", "cancelled", "cancelled")
    trips = []
    for n, status in enumerate(statuses):
        origin, destination = ROUTES[n % len(ROUTES)]
        planned = today + timedelta(days=n + 1) if status == "assigned" else today - timedelta(
            days=n)
        trip = Trip(
            company_id=company.id, truck_id=trucks[n].id, driver_id=drivers[n].id,
            origin=origin, destination=destination, planned_date=planned, status=status,
            created_at=now - timedelta(days=n + 2),
            started_at=now - timedelta(hours=n + 1) if status in ("started", "completed")
            else None,
            completed_at=now - timedelta(minutes=30) if status == "completed" else None,
            cancelled_at=now - timedelta(days=1) if status == "cancelled" else None,
        )
        trips.append(trip)
    session.add_all(trips)
    session.flush()
    return trips


def _users(session: Session, company: Company, prefix: str, drivers: list[Driver],
           password: str) -> list[SeedLogin]:
    accounts = [
        (f"manager.{prefix}", "fleet_manager", None),
        (f"hr.{prefix}", "hr_officer", None),
        (f"driver.{prefix}.bn", "driver", drivers[0]),  # Bangla reader
        (f"driver.{prefix}.en", "driver", drivers[1]),  # English reader
    ]
    for username, role, driver in accounts:
        session.add(User(company_id=company.id, username=username, role=role,
                         password_hash=hash_password(password),
                         driver_id=driver.id if driver else None))
    return [SeedLogin(company.name, role, username) for username, role, _ in accounts]


def _hr(session: Session, company: Company, drivers: list[Driver], trips: list[Trip],
        now: datetime) -> None:
    templates = {}
    for key, texts in TEMPLATES.items():
        templates[key] = LetterTemplate(company_id=company.id, key=key, updated_at=now, **texts)
    session.add_all(templates.values())
    session.flush()
    licence_rule = LetterRule(
        company_id=company.id, template_id=templates["licence-expiry-warning"].id,
        name="Licence expires within 30 days", fact="licence_days_to_expiry", op="<=",
        value=30, window_days=None, cooldown_days=30, active=True, created_at=now,
        updated_at=now)
    blocked_rule = LetterRule(
        company_id=company.id, template_id=templates["blocked-starts-warning"].id,
        name="Three blocked starts in 10 working days", fact="blocked_starts", op=">=",
        value=3, window_days=10, cooldown_days=30, active=True, created_at=now, updated_at=now)
    session.add_all([licence_rule, blocked_rule])
    session.flush()

    # Three refused starts for the third driver, so the blocked-starts rule matches.
    driver = drivers[2]
    for hours in (2, 26, 50):
        session.add(BlockedStartEvent(
            company_id=company.id, driver_id=driver.id, trip_id=trips[0].id,
            occurred_at=now - timedelta(hours=hours), failures=["LICENCE_EXPIRED"]))

    # One sent and one failed letter from earlier, so the letter list has history.
    template = templates["licence-expiry-warning"]
    for status, recipient, days_ago in (("sent", drivers[4], 60), ("failed", drivers[5], 45)):
        session.add(Letter(
            company_id=company.id, driver_id=recipient.id, template_id=template.id,
            rule_id=licence_rule.id, language=recipient.language,
            subject=template.subject_bn if recipient.language == "bn" else template.subject_en,
            body=f"Sample letter for {recipient.full_name}", to_email=recipient.email,
            status=status, attempts=1 if status == "sent" else 5,
            last_error="MailError: mailbox unavailable" if status == "failed" else None,
            created_at=now - timedelta(days=days_ago),
            sent_at=now - timedelta(days=days_ago) if status == "sent" else None,
        ))


def seed(session: Session, password: str, now: datetime) -> list[SeedLogin]:
    """Load the sample data unless companies already exist; return the logins created."""
    if not password:
        raise ValueError("SEED_PASSWORD is empty: set it in .env before seeding")
    if session.scalar(select(func.count()).select_from(Company)):
        return []
    today = dhaka_date(now)
    logins: list[SeedLogin] = []
    for name, prefix, city, truck_count, driver_count in COMPANIES:
        company = Company(name=name)
        session.add(company)
        session.flush()
        drivers = _drivers(session, company, prefix, driver_count, today)
        trucks = _trucks(session, company, city, truck_count, today)
        trips = _trips(session, company, trucks, drivers, today, now)
        logins += _users(session, company, prefix, drivers, password)
        _hr(session, company, drivers, trips, now)
    session.commit()
    return logins


def main() -> int:
    settings = get_settings()
    if not settings.seed_password:
        sys.stderr.write("SEED_PASSWORD is empty: set it in .env, then run the seed again.\n")
        return 1
    with sessionmaker(bind=get_engine())() as session:
        logins = seed(session, settings.seed_password, SystemClock().now_utc())
    if not logins:
        sys.stdout.write("The database already has data; nothing was added.\n")
        return 0
    sys.stdout.write("Seed data loaded. Log in with these usernames and SEED_PASSWORD:\n")
    for login in logins:
        sys.stdout.write(f"  {login.company:<16} {login.role:<14} {login.username}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
