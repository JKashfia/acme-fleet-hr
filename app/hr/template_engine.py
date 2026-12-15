"""Letter templates are text, never code (D-07, SRS-TPL-02 to SRS-TPL-04).

Placeholders are {{name}} with name from an allow-list. Rendering replaces each
known placeholder in a single pass, so a value that itself looks like a
placeholder is printed as given and never scanned again.
"""

import re
from datetime import date
from typing import TypedDict

ALLOWED_PLACEHOLDERS = (
    "driver_name", "licence_number", "licence_expiry", "company_name",
    "fact_value", "window_days", "letter_date",
)
TEXT_FIELDS = ("subject_en", "body_en", "subject_bn", "body_bn")

_TOKEN = re.compile(r"\{\{(.*?)\}\}", re.DOTALL)
_BANGLA_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


class TemplateProblem(TypedDict, total=False):
    field: str
    problem: str
    placeholder: str


def validate_template(texts: dict[str, str]) -> list[TemplateProblem]:
    """Every problem in the texts, each with the field it is in."""
    problems: list[TemplateProblem] = []
    for field in TEXT_FIELDS:
        text = texts.get(field) or ""
        if not text.strip():
            problems.append(TemplateProblem(field=field, problem="empty"))
            continue
        for match in _TOKEN.finditer(text):
            name = match.group(1).strip()
            if name not in ALLOWED_PLACEHOLDERS:
                problems.append(TemplateProblem(
                    field=field, problem="unknown_placeholder", placeholder=name))
        leftover = _TOKEN.sub("", text)
        if "{{" in leftover or "}}" in leftover:
            problems.append(TemplateProblem(field=field, problem="unbalanced_braces"))
    return problems


def render(text: str, values: dict[str, str]) -> str:
    """Replace each allowed placeholder with its value as plain text, in one pass."""

    def _replace(match: re.Match[str]) -> str:
        name = match.group(1).strip()
        return values.get(name, match.group(0)) if name in ALLOWED_PLACEHOLDERS else match.group(0)

    return _TOKEN.sub(_replace, text)


def localise_digits(text: str, language: str) -> str:
    """Bangla digits in Bangla letters; English letters keep 0-9."""
    return text.translate(_BANGLA_DIGITS) if language == "bn" else text


def format_date(day: date, language: str) -> str:
    """YYYY-MM-DD, with Bangla digits for Bangla (SRS-TPL-04)."""
    return localise_digits(day.isoformat(), language)


def letter_values(*, driver_name: str, licence_number: str, licence_expiry: date,
                  company_name: str, fact_value: int, window_days: int | None, today: date,
                  language: str) -> dict[str, str]:
    """Values for every placeholder, written for the letter's language."""
    return {
        "driver_name": driver_name,
        "licence_number": licence_number,
        "licence_expiry": format_date(licence_expiry, language),
        "company_name": company_name,
        "fact_value": localise_digits(str(fact_value), language),
        "window_days": localise_digits(str(window_days), language) if window_days else "",
        "letter_date": format_date(today, language),
    }
