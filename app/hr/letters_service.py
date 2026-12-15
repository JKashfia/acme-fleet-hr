"""Letters and the outbox (US-08). Queueing is used by the rule run."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.fleet.models import Driver
from app.hr.models import Letter, LetterRule, LetterTemplate
from app.hr.template_engine import render


def rendered_texts(template: LetterTemplate, language: str,
                   values: dict[str, str]) -> tuple[str, str]:
    """Subject and body in the given language."""
    if language == "bn":
        return render(template.subject_bn, values), render(template.body_bn, values)
    return render(template.subject_en, values), render(template.body_en, values)


def queue_letter(session: Session, company_id: int, driver: Driver, rule: LetterRule,
                 template: LetterTemplate, values: dict[str, str], now: datetime) -> Letter:
    """Add a pending letter in the driver's language, due now; the caller commits."""
    subject, body = rendered_texts(template, driver.language, values)
    letter = Letter(
        company_id=company_id, driver_id=driver.id, template_id=template.id, rule_id=rule.id,
        language=driver.language, subject=subject, body=body, to_email=driver.email,
        status="pending", attempts=0, next_attempt_at=now, created_at=now,
    )
    session.add(letter)
    session.flush()
    return letter
