"""Letters and the outbox (US-08): queue, send with retries, list and retry by hand."""

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.pagination import PageParams
from app.fleet.models import Driver
from app.hr import repository
from app.hr.mail import MailSender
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


# Outbox (SRS-OUT-02, SRS-OUT-03)

_RETRY_MINUTES = {1: 1, 2: 5, 3: 15, 4: 60}
MAX_ATTEMPTS = 5


def next_attempt_delay(attempts: int) -> timedelta | None:
    """Wait after failed attempt n: 1, 5, 15, 60 minutes; None after attempt 5 (failed)."""
    minutes = _RETRY_MINUTES.get(attempts)
    return timedelta(minutes=minutes) if minutes is not None else None


def _error_text(error: Exception) -> str:
    return f"{type(error).__name__}: {error}"[:500]


def process_outbox(session: Session, company_id: int, sender: MailSender,
                   now: datetime) -> dict[str, int]:
    """Send the company's due pending letters; each result is saved as it happens."""
    result = {"sent": 0, "retry_scheduled": 0, "failed": 0}
    for letter in repository.due_letters(session, company_id, now):
        letter.attempts += 1
        try:
            sender.send(letter.to_email, letter.subject, letter.body)
        except Exception as error:  # any sender failure is retried, never raised to the caller
            letter.last_error = _error_text(error)
            delay = next_attempt_delay(letter.attempts)
            if delay is None:
                letter.status, letter.next_attempt_at = "failed", None
                result["failed"] += 1
            else:
                letter.next_attempt_at = now + delay
                result["retry_scheduled"] += 1
        else:
            letter.status, letter.sent_at = "sent", now
            letter.next_attempt_at, letter.last_error = None, None
            result["sent"] += 1
        session.commit()
    return result


# Letters (SRS-OUT-04)

def list_letters(session: Session, company_id: int, status: str | None, driver_id: int | None,
                 params: PageParams) -> tuple[list[Letter], int]:
    return repository.list_letters(session, company_id, status, driver_id, params)


def retry_letter(session: Session, company_id: int, letter_id: int, now: datetime) -> Letter:
    """Move a failed letter back to pending with attempts reset, due now."""
    letter = repository.get_letter(session, company_id, letter_id)
    if letter is None:
        raise AppError("NOT_FOUND", 404)
    if letter.status != "failed":
        raise AppError("VALIDATION_ERROR", 422, details={"fields": [{
            "field": "status", "location": "path",
            "reason": f"Only failed letters can be retried; this letter is {letter.status}",
        }]})
    letter.status, letter.attempts, letter.next_attempt_at = "pending", 0, now
    session.commit()
    session.refresh(letter)
    return letter
