"""Rule evaluation: fact values, comparison and the send-or-skip decision (D-02, D-04, D-08).

Nothing here writes to the database; the rules service decides whether to queue.
"""

import operator
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.core.dates import (
    cool_down_next_date,
    dhaka_date,
    dhaka_midnight_utc,
    working_window_start,
)
from app.fleet.models import Driver
from app.hr import repository
from app.hr.schemas import RuleCondition
from app.trips.repository import count_blocked_starts

_OPERATORS: dict[str, Callable[[int, int], bool]] = {
    "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge, "==": operator.eq,
}


@dataclass(frozen=True)
class RuleSpec:
    """A rule to evaluate: a saved rule, or an unsaved one for a dry run (rule_id None)."""

    rule_id: int | None
    condition: RuleCondition
    template_id: int
    cooldown_days: int


@dataclass(frozen=True)
class Decision:
    matched: bool
    send: bool
    fact_value: int
    reason: str


def licence_days_to_expiry(expiry: date, today: date) -> int:
    """Calendar days from today's Dhaka date to the expiry date (SRS-RUL-02)."""
    return (expiry - today).days


def matches(value: int, op: str, threshold: int) -> bool:
    return _OPERATORS[op](value, threshold)


def fact_value(session: Session, company_id: int, driver: Driver, condition: RuleCondition,
               now: datetime) -> int:
    today = dhaka_date(now)
    if condition.fact == "licence_days_to_expiry":
        return licence_days_to_expiry(driver.licence_expiry, today)
    # blocked_starts: events from 00:00 Dhaka on the window's first working day (SRS-RUL-03).
    since = dhaka_midnight_utc(working_window_start(today, condition.window_days or 1))
    return count_blocked_starts(session, company_id, driver.id, since)


def decide(session: Session, company_id: int, rule: RuleSpec, driver: Driver,
           now: datetime) -> Decision:
    """Send or skip, with the reason; the cool-down is keyed on driver + template (D-04)."""
    value = fact_value(session, company_id, driver, rule.condition, now)
    if not matches(value, rule.condition.op, rule.condition.value):
        return Decision(False, False, value, "condition not met")
    today = dhaka_date(now)
    window_start = dhaka_midnight_utc(working_window_start(today, rule.cooldown_days))
    last = repository.latest_letter_since(
        session, company_id, driver.id, rule.template_id, window_start)
    if last is not None:
        next_date = cool_down_next_date(dhaka_date(last.created_at), rule.cooldown_days)
        return Decision(True, False, value,
                        f"cool-down: next letter possible on {next_date.isoformat()}")
    return Decision(True, True, value, "condition met")
