"""Database access for HR records. Every function takes company_id (D-09)."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.pagination import PageParams, paginate
from app.hr.models import Letter, LetterRule, LetterTemplate

RULE_SORTS = {
    "id": LetterRule.id,
    "name": LetterRule.name,
    "created_at": LetterRule.created_at,
}
LETTER_SORTS = {
    "id": Letter.id,
    "created_at": Letter.created_at,
    "status": Letter.status,
}
TEMPLATE_SORTS = {
    "id": LetterTemplate.id,
    "key": LetterTemplate.key,
    "updated_at": LetterTemplate.updated_at,
}


def get_template(session: Session, company_id: int, template_id: int) -> LetterTemplate | None:
    return session.scalar(select(LetterTemplate).where(
        LetterTemplate.id == template_id, LetterTemplate.company_id == company_id))


def template_key_taken(session: Session, company_id: int, key: str,
                       except_id: int | None) -> bool:
    query = select(LetterTemplate.id).where(
        LetterTemplate.company_id == company_id, LetterTemplate.key == key)
    if except_id is not None:
        query = query.where(LetterTemplate.id != except_id)
    return session.scalar(query) is not None


def list_templates(session: Session, company_id: int,
                   params: PageParams) -> tuple[list[LetterTemplate], int]:
    query = select(LetterTemplate).where(LetterTemplate.company_id == company_id)
    return paginate(session, query, params, TEMPLATE_SORTS, "key", LetterTemplate.id)


def get_rule(session: Session, company_id: int, rule_id: int) -> LetterRule | None:
    return session.scalar(select(LetterRule).where(
        LetterRule.id == rule_id, LetterRule.company_id == company_id))


def active_rule_for_template(session: Session, company_id: int, template_id: int,
                             except_id: int | None) -> LetterRule | None:
    """The active rule that already owns a template, if any (D-03)."""
    query = select(LetterRule).where(
        LetterRule.company_id == company_id, LetterRule.template_id == template_id,
        LetterRule.active.is_(True))
    if except_id is not None:
        query = query.where(LetterRule.id != except_id)
    return session.scalar(query)


def active_rules(session: Session, company_id: int) -> list[LetterRule]:
    return list(session.scalars(select(LetterRule).where(
        LetterRule.company_id == company_id, LetterRule.active.is_(True)
    ).order_by(LetterRule.id)))


def list_rules(session: Session, company_id: int, active: bool | None,
               params: PageParams) -> tuple[list[LetterRule], int]:
    query = select(LetterRule).where(LetterRule.company_id == company_id)
    if active is not None:
        query = query.where(LetterRule.active.is_(active))
    return paginate(session, query, params, RULE_SORTS, "id", LetterRule.id)


def latest_letter_since(session: Session, company_id: int, driver_id: int, template_id: int,
                        since_utc: datetime) -> Letter | None:
    """Newest letter of any status for company + driver + template since a moment (D-04)."""
    return session.scalar(select(Letter).where(
        Letter.company_id == company_id, Letter.driver_id == driver_id,
        Letter.template_id == template_id, Letter.created_at >= since_utc,
    ).order_by(Letter.created_at.desc(), Letter.id.desc()).limit(1))


def get_letter(session: Session, company_id: int, letter_id: int) -> Letter | None:
    return session.scalar(select(Letter).where(
        Letter.id == letter_id, Letter.company_id == company_id))


def due_letters(session: Session, company_id: int, now: datetime) -> list[Letter]:
    """Pending letters whose next attempt time has come, oldest first."""
    return list(session.scalars(select(Letter).where(
        Letter.company_id == company_id, Letter.status == "pending",
        Letter.next_attempt_at <= now,
    ).order_by(Letter.next_attempt_at, Letter.id)))


def list_letters(session: Session, company_id: int, status: str | None, driver_id: int | None,
                 params: PageParams) -> tuple[list[Letter], int]:
    query = select(Letter).where(Letter.company_id == company_id)
    if status is not None:
        query = query.where(Letter.status == status)
    if driver_id is not None:
        query = query.where(Letter.driver_id == driver_id)
    return paginate(session, query, params, LETTER_SORTS, "-created_at", Letter.id)
