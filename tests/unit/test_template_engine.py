"""Templates are text, never code (D-07, SRS-TPL-04)."""

from datetime import date

from app.hr.template_engine import letter_values, render, validate_template

GOOD = {
    "subject_en": "Hello {{driver_name}}",
    "body_en": "Licence {{licence_number}} expires {{licence_expiry}}.",
    "subject_bn": "নমস্কার {{driver_name}}",
    "body_bn": "{{company_name}}, {{letter_date}}",
}


def test_template_validation_finds_unknown_and_unbalanced_placeholders():
    """QA-84: each problem listed with its field."""
    assert validate_template(GOOD) == []

    problems = validate_template(GOOD | {
        "subject_en": "Pay {{salary}}",
        "body_en": "Hello {{driver_name}",
        "body_bn": "Hello }} there {{ fact_value }}",
        "subject_bn": "   ",
    })

    assert problems == [
        {"field": "subject_en", "problem": "unknown_placeholder", "placeholder": "salary"},
        {"field": "body_en", "problem": "unbalanced_braces"},
        {"field": "subject_bn", "problem": "empty"},
        {"field": "body_bn", "problem": "unbalanced_braces"},
    ]


def test_render_does_not_execute_or_rescan_values():
    """QA-85: '{% import os %}' stays as text; a value that looks like a placeholder is printed."""
    text = "{% import os %} Dear {{driver_name}}, licence {{licence_number}}."
    values = {"driver_name": "{{licence_number}}", "licence_number": "DK-1"}

    assert render(text, values) == "{% import os %} Dear {{licence_number}}, licence DK-1."


def test_bangla_letter_dates_use_bangla_digits():
    """QA-86: 2026-12-14 renders as ২০২৬-১২-১৪."""
    common = {"driver_name": "করিম", "licence_number": "DK-1",
              "licence_expiry": date(2027, 1, 5), "company_name": "Acme",
              "fact_value": 3, "window_days": 30, "today": date(2026, 12, 14)}

    bangla = letter_values(**common, language="bn")
    english = letter_values(**common, language="en")

    assert bangla["letter_date"] == "২০২৬-১২-১৪"
    assert bangla["licence_expiry"] == "২০২৭-০১-০৫"
    assert bangla["fact_value"] == "৩"
    assert english["letter_date"] == "2026-12-14"
    assert english["window_days"] == "30"
