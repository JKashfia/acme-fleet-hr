"""Rule conditions and evaluation (D-02, SRS-RUL-02)."""

from datetime import date

import pytest
from pydantic import ValidationError

from app.hr.evaluator import licence_days_to_expiry, matches
from app.hr.schemas import RuleCondition


def _error_locations(data: dict) -> list[tuple]:
    with pytest.raises(ValidationError) as caught:
        RuleCondition(**data)
    return [error["loc"] for error in caught.value.errors()]


def test_rule_condition_validation_per_fact():
    """QA-87: window required for blocked_starts, forbidden for the licence fact."""
    assert RuleCondition(fact="blocked_starts", op=">=", value=3, window_days=30).window_days == 30
    assert RuleCondition(fact="licence_days_to_expiry", op="<=", value=30).window_days is None

    assert _error_locations({"fact": "blocked_starts", "op": ">=", "value": 3}) == [
        ("window_days",)]
    assert _error_locations({"fact": "licence_days_to_expiry", "op": "<=", "value": 30,
                             "window_days": 10}) == [("window_days",)]
    assert _error_locations({"fact": "blocked_starts", "op": ">=", "value": 3,
                             "window_days": 366}) == [("window_days",)]


def test_rule_operators_compare_fact_and_value():
    """QA-88: each of <, <=, >, >=, == gives the right result."""
    cases = [
        ("<", 2, 3, True), ("<", 3, 3, False),
        ("<=", 3, 3, True), ("<=", 4, 3, False),
        (">", 4, 3, True), (">", 3, 3, False),
        (">=", 3, 3, True), (">=", 2, 3, False),
        ("==", 3, 3, True), ("==", 4, 3, False),
    ]
    for op, value, threshold, expected in cases:
        assert matches(value, op, threshold) is expected, (op, value, threshold)


def test_licence_days_to_expiry_uses_calendar_days():
    """QA-69: expiry today gives 0; expiry in 7 days gives 7 across a weekend."""
    today = date(2026, 12, 14)  # Monday; the 7 days include Friday and Saturday
    assert licence_days_to_expiry(date(2026, 12, 14), today) == 0
    assert licence_days_to_expiry(date(2026, 12, 21), today) == 7
    assert licence_days_to_expiry(date(2026, 12, 10), today) == -4
