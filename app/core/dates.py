"""Dhaka dates, document validity and working-day arithmetic (D-01, D-04, D-08, NFR-02)."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

DHAKA = ZoneInfo("Asia/Dhaka")

# Python weekday(): Monday is 0 ... Sunday is 6. Friday (4) and Saturday (5) are the weekend.
WEEKEND = {4, 5}


def dhaka_date(moment_utc: datetime) -> date:
    """Calendar date in Dhaka for a UTC moment."""
    return moment_utc.astimezone(DHAKA).date()


def is_valid_on(expiry: date, day: date) -> bool:
    """A document is valid only on days strictly before its expiry date (D-01)."""
    return day < expiry


def is_working_day(day: date) -> bool:
    """Sunday to Thursday are working days (D-08)."""
    return day.weekday() not in WEEKEND


def working_window_start(today: date, working_days: int) -> date:
    """First day of a window of N working days ending today (D-08).

    Today counts if it is a working day. The window runs from 00:00 Dhaka on the
    returned date until now, so weekend days inside it are included.
    """
    if working_days < 1:
        raise ValueError("working_days must be at least 1")
    day = today
    counted = 0
    while True:
        if is_working_day(day):
            counted += 1
            if counted == working_days:
                return day
        day -= timedelta(days=1)


def cool_down_next_date(sent_on: date, working_days: int) -> date:
    """First date on which a letter created on sent_on no longer blocks a new one (D-04).

    A new letter is blocked while sent_on lies inside the cool-down window, so the
    next date is the first day whose window starts after sent_on.
    """
    day = sent_on + timedelta(days=1)
    while working_window_start(day, working_days) <= sent_on:
        day += timedelta(days=1)
    return day


def dhaka_midnight_utc(day: date) -> datetime:
    """00:00 Dhaka on the given date, as an aware datetime (comparable with UTC values)."""
    return datetime(day.year, day.month, day.day, tzinfo=DHAKA)


def to_dhaka_iso(moment_utc: datetime | None) -> str | None:
    """ISO 8601 text in Dhaka time, e.g. 2026-12-14T15:30:00+06:00."""
    if moment_utc is None:
        return None
    return moment_utc.astimezone(DHAKA).isoformat()
