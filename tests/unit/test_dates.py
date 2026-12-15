"""Business rules on dates: D-01, D-04, D-08 and NFR-02."""

from datetime import UTC, date, datetime

from app.core.dates import (
    cool_down_next_date,
    dhaka_date,
    is_valid_on,
    to_dhaka_iso,
    working_window_start,
)


def test_document_invalid_on_expiry_date():
    """QA-80: valid on D-1; invalid on D and D+1."""
    expiry = date(2026, 12, 14)
    assert is_valid_on(expiry, date(2026, 12, 13)) is True
    assert is_valid_on(expiry, date(2026, 12, 14)) is False
    assert is_valid_on(expiry, date(2026, 12, 15)) is False


def test_dhaka_date_from_utc_around_midnight():
    """QA-81: 17:59 UTC is the same Dhaka date; 18:00 UTC is the next."""
    assert dhaka_date(datetime(2026, 12, 13, 17, 59, tzinfo=UTC)) == date(2026, 12, 13)
    assert dhaka_date(datetime(2026, 12, 13, 18, 0, tzinfo=UTC)) == date(2026, 12, 14)
    assert to_dhaka_iso(datetime(2026, 12, 13, 18, 0, tzinfo=UTC)) == "2026-12-14T00:00:00+06:00"


def test_working_day_window_start_skips_friday_and_saturday():
    """QA-82: from Sunday 2026-12-20, 2 working days starts Thursday 2026-12-17."""
    assert working_window_start(date(2026, 12, 20), 2) == date(2026, 12, 17)
    # A Friday today does not count; one working day goes back to Thursday.
    assert working_window_start(date(2026, 12, 18), 1) == date(2026, 12, 17)
    # A working day today counts as the first day.
    assert working_window_start(date(2026, 12, 14), 1) == date(2026, 12, 14)


def test_cool_down_next_possible_date_in_working_days():
    """QA-83: a letter on 2026-12-14 with 30 working days gives 2027-01-25."""
    assert cool_down_next_date(date(2026, 12, 14), 30) == date(2027, 1, 25)
    # On the day before, the letter of 2026-12-14 is still inside the window.
    assert working_window_start(date(2027, 1, 24), 30) == date(2026, 12, 14)
