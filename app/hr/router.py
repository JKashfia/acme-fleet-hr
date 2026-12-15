"""HR routes (HR officers only): templates. Rules, letters and the outbox follow."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.auth.dependencies import CurrentUser, hr_officer_only
from app.core.clock import ClockDep
from app.core.database import SessionDep
from app.core.errors import error_responses
from app.core.pagination import Page, PageDep, page_of
from app.hr import templates_service
from app.hr.schemas import TemplateCreate, TemplateOut, TemplateUpdate

router = APIRouter(prefix="/api/v1/hr")

HrOfficer = Annotated[CurrentUser, Depends(hr_officer_only)]

_TEMPLATE_ERRORS = {
    409: ("DUPLICATE", {"field": "key"}),
    422: ("TEMPLATE_INVALID", {"problems": [
        {"field": "body_bn", "problem": "unknown_placeholder", "placeholder": "salary"}]}),
}


# Templates

@router.get("/templates", tags=["HR templates"], response_model=Page[TemplateOut],
            summary="List letter templates",
            description="Paged and sorted by id, key or updated_at.",
            responses=error_responses(401, 403, 422))
def list_templates(user: HrOfficer, session: SessionDep, page: PageDep):
    items, total = templates_service.list_templates(session, user.company_id, page)
    return page_of(items, page, total)


@router.post("/templates", tags=["HR templates"], status_code=201, response_model=TemplateOut,
             summary="Add a letter template",
             description="English and Bangla subject and body are all required. Allowed "
                         "placeholders: {{driver_name}}, {{licence_number}}, {{licence_expiry}}, "
                         "{{company_name}}, {{fact_value}}, {{window_days}}, {{letter_date}}.",
             responses=error_responses(401, 403, 409, 422, examples=_TEMPLATE_ERRORS))
def create_template(body: TemplateCreate, user: HrOfficer, session: SessionDep,
                    clock: ClockDep):
    return templates_service.create_template(session, user.company_id, body, clock.now_utc())


@router.get("/templates/{template_id}", tags=["HR templates"], response_model=TemplateOut,
            summary="View a letter template", responses=error_responses(401, 403, 404))
def get_template(template_id: int, user: HrOfficer, session: SessionDep):
    return templates_service.get_template(session, user.company_id, template_id)


@router.patch("/templates/{template_id}", tags=["HR templates"], response_model=TemplateOut,
              summary="Update a letter template",
              responses=error_responses(401, 403, 404, 409, 422, examples=_TEMPLATE_ERRORS))
def update_template(template_id: int, body: TemplateUpdate, user: HrOfficer,
                    session: SessionDep, clock: ClockDep):
    return templates_service.update_template(
        session, user.company_id, template_id, body, clock.now_utc())
