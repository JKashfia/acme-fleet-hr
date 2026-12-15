"""Letter templates within the HR officer's company (US-06, SRS-TPL-01 to SRS-TPL-03)."""

from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.pagination import PageParams
from app.hr import repository
from app.hr.models import LetterTemplate
from app.hr.schemas import TemplateCreate, TemplateUpdate
from app.hr.template_engine import TEXT_FIELDS, validate_template


def _check_texts(texts: dict[str, str]) -> None:
    problems = validate_template(texts)
    if problems:
        raise AppError("TEMPLATE_INVALID", 422, details={"problems": problems})


def _duplicate_key() -> AppError:
    return AppError("DUPLICATE", 409, details={"field": "key"}, values={"field": "key"})


def _commit(session: Session, template: LetterTemplate) -> None:
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise _duplicate_key() from None
    session.refresh(template)


def get_template(session: Session, company_id: int, template_id: int) -> LetterTemplate:
    template = repository.get_template(session, company_id, template_id)
    if template is None:
        raise AppError("NOT_FOUND", 404)
    return template


def create_template(session: Session, company_id: int, data: TemplateCreate,
                    now: datetime) -> LetterTemplate:
    _check_texts(data.model_dump())
    if repository.template_key_taken(session, company_id, data.key, None):
        raise _duplicate_key()
    template = LetterTemplate(company_id=company_id, updated_at=now, **data.model_dump())
    session.add(template)
    _commit(session, template)
    return template


def update_template(session: Session, company_id: int, template_id: int, data: TemplateUpdate,
                    now: datetime) -> LetterTemplate:
    template = get_template(session, company_id, template_id)
    changes = data.model_dump(exclude_unset=True)
    merged = {field: changes.get(field, getattr(template, field)) for field in TEXT_FIELDS}
    _check_texts(merged)
    key = changes.get("key")
    if key and repository.template_key_taken(session, company_id, key, template.id):
        raise _duplicate_key()
    for name, value in changes.items():
        setattr(template, name, value)
    template.updated_at = now
    _commit(session, template)
    return template


def list_templates(session: Session, company_id: int,
                   params: PageParams) -> tuple[list[LetterTemplate], int]:
    return repository.list_templates(session, company_id, params)
