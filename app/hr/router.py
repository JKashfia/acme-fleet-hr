"""HR routes (HR officers only): templates, rules, letters and the outbox."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.auth.dependencies import CurrentUser, hr_officer_only
from app.core.clock import ClockDep
from app.core.database import SessionDep
from app.core.errors import error_responses
from app.core.pagination import Page, PageDep, page_of
from app.hr import letters_service, rules_service, templates_service
from app.hr.evaluator import RuleSpec
from app.hr.mail import MailSender, get_mail_sender
from app.hr.schemas import (
    DryRunReport,
    LetterOut,
    LetterStatus,
    OutboxResult,
    RuleCreate,
    RuleOut,
    RuleUpdate,
    RunReport,
    TemplateCreate,
    TemplateOut,
    TemplateUpdate,
)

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


# Rules

_RULE_ERRORS = {
    404: ("NOT_FOUND", {"field": "template_id"}),
    409: ("RULE_CONFLICT", {"existing_rule_id": 4, "existing_rule_name": "Blocked starts warning"}),
    422: ("VALIDATION_ERROR", {"fields": [{
        "field": "condition.window_days", "location": "body",
        "reason": "Value error, window_days is required for blocked_starts"}]}),
}


@router.get("/rules", tags=["HR rules"], response_model=Page[RuleOut], summary="List rules",
            description="Paged and sorted by id, name or created_at; filter by active.",
            responses=error_responses(401, 403, 422))
def list_rules(user: HrOfficer, session: SessionDep, page: PageDep,
               active: Annotated[bool | None, Query()] = None):
    items, total = rules_service.list_rules(session, user.company_id, active, page)
    return page_of([rules_service.rule_out(session, rule) for rule in items], page, total)


@router.post("/rules", tags=["HR rules"], status_code=201, response_model=RuleOut,
             summary="Add a rule",
             description="Facts: licence_days_to_expiry (calendar days) or blocked_starts "
                         "(needs window_days, in working days). One active rule per template.",
             responses=error_responses(401, 403, 404, 409, 422, examples=_RULE_ERRORS))
def create_rule(body: RuleCreate, user: HrOfficer, session: SessionDep, clock: ClockDep):
    rule = rules_service.create_rule(session, user.company_id, body, clock.now_utc())
    return rules_service.rule_out(session, rule)


@router.post("/rules/dry-run", tags=["HR rules"], response_model=DryRunReport,
             summary="Dry-run an unsaved rule",
             description="Shows what the rule would do now. Nothing is saved or sent.",
             responses=error_responses(401, 403, 404, 422, examples=_RULE_ERRORS))
def dry_run_draft(body: RuleCreate, user: HrOfficer, session: SessionDep, clock: ClockDep):
    spec = RuleSpec(None, body.condition, body.template_id, body.cooldown_days)
    return rules_service.dry_run(session, user.company_id, spec, clock.now_utc())


@router.post("/rules/run", tags=["HR rules"], response_model=RunReport,
             summary="Run all active rules",
             description="Queues one letter per matching driver and template, outside the "
                         "cool-down, in one transaction. Letters are sent by the outbox.",
             responses=error_responses(401, 403))
def run_rules(user: HrOfficer, session: SessionDep, clock: ClockDep):
    return rules_service.run_all(session, user.company_id, clock.now_utc())


@router.get("/rules/{rule_id}", tags=["HR rules"], response_model=RuleOut, summary="View a rule",
            responses=error_responses(401, 403, 404))
def get_rule(rule_id: int, user: HrOfficer, session: SessionDep):
    return rules_service.rule_out(session, rules_service.get_rule(session, user.company_id,
                                                                  rule_id))


@router.patch("/rules/{rule_id}", tags=["HR rules"], response_model=RuleOut,
              summary="Update, activate or deactivate a rule",
              responses=error_responses(401, 403, 404, 409, 422, examples=_RULE_ERRORS))
def update_rule(rule_id: int, body: RuleUpdate, user: HrOfficer, session: SessionDep,
                clock: ClockDep):
    rule = rules_service.update_rule(session, user.company_id, rule_id, body, clock.now_utc())
    return rules_service.rule_out(session, rule)


@router.post("/rules/{rule_id}/dry-run", tags=["HR rules"], response_model=DryRunReport,
             summary="Dry-run a saved rule",
             description="Shows what the rule would do now. Nothing is saved or sent.",
             responses=error_responses(401, 403, 404))
def dry_run_rule(rule_id: int, user: HrOfficer, session: SessionDep, clock: ClockDep):
    rule = rules_service.get_rule(session, user.company_id, rule_id)
    return rules_service.dry_run(session, user.company_id, rules_service.spec_of(rule),
                                 clock.now_utc())


# Letters and outbox

_RETRY_ERRORS = {422: ("VALIDATION_ERROR", {"fields": [{
    "field": "status", "location": "path",
    "reason": "Only failed letters can be retried; this letter is sent"}]})}


@router.get("/letters", tags=["HR letters"], response_model=Page[LetterOut],
            summary="List letters",
            description="Paged and sorted (id, created_at, status; newest first by default); "
                        "filter by status and driver_id.",
            responses=error_responses(401, 403, 422))
def list_letters(user: HrOfficer, session: SessionDep, page: PageDep,
                 status: Annotated[LetterStatus | None, Query()] = None,
                 driver_id: Annotated[int | None, Query()] = None):
    items, total = letters_service.list_letters(session, user.company_id, status, driver_id,
                                                page)
    return page_of(items, page, total)


@router.post("/letters/{letter_id}/retry", tags=["HR letters"], response_model=LetterOut,
             summary="Retry a failed letter",
             description="Moves a failed letter back to pending with attempts reset.",
             responses=error_responses(401, 403, 404, 422, examples=_RETRY_ERRORS))
def retry_letter(letter_id: int, user: HrOfficer, session: SessionDep, clock: ClockDep):
    return letters_service.retry_letter(session, user.company_id, letter_id, clock.now_utc())


@router.post("/outbox/process", tags=["HR letters"], response_model=OutboxResult,
             summary="Send due letters",
             description="Sends the company's pending letters that are due. A failed send is "
                         "retried 1, 5, 15 and 60 minutes later; after the fifth failure the "
                         "letter is marked failed.",
             responses=error_responses(401, 403))
def process_outbox(user: HrOfficer, session: SessionDep, clock: ClockDep,
                   sender: Annotated[MailSender, Depends(get_mail_sender)]):
    return letters_service.process_outbox(session, user.company_id, sender, clock.now_utc())
