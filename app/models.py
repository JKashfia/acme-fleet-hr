"""Imports every model so Base.metadata knows all 10 tables (used by Alembic and tests)."""

from app.auth.models import Company, User
from app.core.database import Base
from app.fleet.models import Driver, Truck
from app.hr.models import Letter, LetterRule, LetterTemplate
from app.idempotency.models import IdempotencyRecord
from app.trips.models import BlockedStartEvent, Trip

__all__ = [
    "Base",
    "BlockedStartEvent",
    "Company",
    "Driver",
    "IdempotencyRecord",
    "Letter",
    "LetterRule",
    "LetterTemplate",
    "Trip",
    "Truck",
    "User",
]
