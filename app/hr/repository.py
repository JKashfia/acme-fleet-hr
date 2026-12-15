"""Database access for HR records. Every function takes company_id (D-09)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.pagination import PageParams, paginate
from app.hr.models import LetterTemplate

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
