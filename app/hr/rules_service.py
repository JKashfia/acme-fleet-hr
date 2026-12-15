"""Letter rules: save with checks, dry run and run (US-06, US-07; D-02 to D-04).

Rules are data. A dry run reads only. A run evaluates every active rule of the
company and queues letters in one write transaction (SRS-RUL-06).
"""

from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.models import Company
from app.core.dates import dhaka_date, to_dhaka_iso
from app.core.errors import AppError
from app.core.pagination import PageParams
from app.fleet.models import Driver
from app.hr import repository
from app.hr.evaluator import Decision, RuleSpec, decide
from app.hr.letters_service import queue_letter, rendered_texts
from app.hr.models import LetterRule, LetterTemplate
from app.hr.schemas import RuleCondition, RuleCreate, RuleUpdate
from app.hr.template_engine import letter_values

_OP_WORDS = {
    ">=": "{v} or more", ">": "more than {v}", "<=": "{v} or fewer", "<": "fewer than {v}",
    "==": "exactly {v}",
}


# Saved rules

def condition_of(rule: LetterRule) -> RuleCondition:
    return RuleCondition(fact=rule.fact, op=rule.op, value=rule.value,
                         window_days=rule.window_days)


def summary(condition: RuleCondition, template_key: str, cooldown_days: int) -> str:
    """The rule in plain words (SRS-RUL-05)."""
    amount = _OP_WORDS[condition.op].format(v=condition.value)
    if condition.fact == "blocked_starts":
        who = (f"Drivers with {amount} blocked trip starts in the last "
               f"{condition.window_days} working days")
    else:
        who = f"Drivers whose licence expires in {amount} days"
    return f"{who} get letter '{template_key}'; cool-down {cooldown_days} working days"


def rule_out(session: Session, rule: LetterRule) -> dict[str, Any]:
    template = session.get(LetterTemplate, rule.template_id)
    condition = condition_of(rule)
    return {
        "id": rule.id, "company_id": rule.company_id, "name": rule.name,
        "condition": condition, "template_id": rule.template_id,
        "cooldown_days": rule.cooldown_days, "active": rule.active,
        "summary": summary(condition, template.key if template else "?", rule.cooldown_days),
        "created_at": rule.created_at, "updated_at": rule.updated_at,
    }


def _template(session: Session, company_id: int, template_id: int) -> LetterTemplate:
    template = repository.get_template(session, company_id, template_id)
    if template is None:
        raise AppError("NOT_FOUND", 404, details={"field": "template_id"})
    return template


def _check_clash(session: Session, company_id: int, template_id: int,
                 except_id: int | None) -> None:
    """At most one active rule per (company, template) (D-03)."""
    existing = repository.active_rule_for_template(session, company_id, template_id, except_id)
    if existing is not None:
        raise AppError("RULE_CONFLICT", 409, details={
            "existing_rule_id": existing.id, "existing_rule_name": existing.name})


def _commit(session: Session, rule: LetterRule) -> None:
    try:
        session.commit()
    except IntegrityError:
        # Two saves raced past the check; the database index still keeps one active rule.
        session.rollback()
        raise AppError("RULE_CONFLICT", 409, details={}) from None
    session.refresh(rule)


def get_rule(session: Session, company_id: int, rule_id: int) -> LetterRule:
    rule = repository.get_rule(session, company_id, rule_id)
    if rule is None:
        raise AppError("NOT_FOUND", 404)
    return rule


def create_rule(session: Session, company_id: int, data: RuleCreate,
                now: datetime) -> LetterRule:
    _template(session, company_id, data.template_id)
    if data.active:
        _check_clash(session, company_id, data.template_id, None)
    rule = LetterRule(
        company_id=company_id, name=data.name, template_id=data.template_id,
        cooldown_days=data.cooldown_days, active=data.active, created_at=now, updated_at=now,
        **data.condition.model_dump(),
    )
    session.add(rule)
    _commit(session, rule)
    return rule


def update_rule(session: Session, company_id: int, rule_id: int, data: RuleUpdate,
                now: datetime) -> LetterRule:
    rule = get_rule(session, company_id, rule_id)
    changes = data.model_dump(exclude_unset=True, exclude={"condition"})
    template_id = changes.get("template_id", rule.template_id)
    active = changes.get("active", rule.active)
    if "template_id" in changes:
        _template(session, company_id, template_id)
    if active:
        _check_clash(session, company_id, template_id, rule.id)
    for name, value in changes.items():
        setattr(rule, name, value)
    if data.condition is not None:
        for name, value in data.condition.model_dump().items():
            setattr(rule, name, value)
    rule.updated_at = now
    _commit(session, rule)
    return rule


def list_rules(session: Session, company_id: int, active: bool | None,
               params: PageParams) -> tuple[list[LetterRule], int]:
    return repository.list_rules(session, company_id, active, params)


# Dry run and run

def _drivers(session: Session, company_id: int) -> list[Driver]:
    return list(session.scalars(
        select(Driver).where(Driver.company_id == company_id).order_by(Driver.id)))


def _evaluate(session: Session, company_id: int, spec: RuleSpec, template: LetterTemplate,
              now: datetime) -> tuple[int, list[tuple[Driver, Decision, dict[str, str]]]]:
    """(drivers checked, [(driver, decision, letter values)] for every matching driver)."""
    company = session.get(Company, company_id)
    drivers = _drivers(session, company_id)
    matched = []
    for driver in drivers:
        decision = decide(session, company_id, spec, driver, now)
        if not decision.matched:
            continue
        values = letter_values(
            driver_name=driver.full_name, licence_number=driver.licence_number,
            licence_expiry=driver.licence_expiry, company_name=company.name if company else "",
            fact_value=decision.fact_value, window_days=spec.condition.window_days,
            today=dhaka_date(now), language=driver.language,
        )
        matched.append((driver, decision, values))
    return len(drivers), matched


def _item(driver: Driver, decision: Decision, template: LetterTemplate, values: dict[str, str],
          verdict: str, letter_id: int | None = None) -> dict[str, Any]:
    subject, body = rendered_texts(template, driver.language, values)
    return {
        "driver_id": driver.id, "driver_name": driver.full_name, "language": driver.language,
        "fact_value": decision.fact_value, "decision": verdict, "reason": decision.reason,
        "preview": {"subject": subject, "body": body}, "letter_id": letter_id,
    }


def dry_run(session: Session, company_id: int, spec: RuleSpec, now: datetime) -> dict[str, Any]:
    """What the rule would do now; writes nothing (SRS-RUL-04, SRS-RUL-05)."""
    template = _template(session, company_id, spec.template_id)
    checked, matched = _evaluate(session, company_id, spec, template, now)
    items = [_item(driver, decision, template, values, "send" if decision.send else "skip")
             for driver, decision, values in matched]
    would_send = sum(1 for item in items if item["decision"] == "send")
    session.rollback()  # nothing to keep: a dry run never writes
    return {
        "rule_id": spec.rule_id,
        "rule_summary": summary(spec.condition, template.key, spec.cooldown_days),
        "evaluated_at_dhaka": to_dhaka_iso(now),
        "totals": {"drivers_checked": checked, "matched": len(items),
                   "would_send": would_send, "would_skip": len(items) - would_send},
        "items": items,
    }


def spec_of(rule: LetterRule) -> RuleSpec:
    return RuleSpec(rule.id, condition_of(rule), rule.template_id, rule.cooldown_days)


def run_all(session: Session, company_id: int, now: datetime) -> dict[str, Any]:
    """Evaluate every active rule and queue letters, all in one transaction (SRS-RUL-06)."""
    reports, letter_ids = [], []
    for rule in repository.active_rules(session, company_id):
        template = _template(session, company_id, rule.template_id)
        checked, matched = _evaluate(session, company_id, spec_of(rule), template, now)
        items = []
        for driver, decision, values in matched:
            if decision.send:
                letter = queue_letter(session, company_id, driver, rule, template, values, now)
                letter_ids.append(letter.id)
                items.append(_item(driver, decision, template, values, "sent_to_outbox",
                                   letter.id))
            else:
                items.append(_item(driver, decision, template, values, "skipped"))
        sent = sum(1 for item in items if item["decision"] == "sent_to_outbox")
        reports.append({
            "rule_id": rule.id,
            "rule_summary": summary(spec_of(rule).condition, template.key, rule.cooldown_days),
            "totals": {"drivers_checked": checked, "matched": len(items),
                       "sent_to_outbox": sent, "skipped": len(items) - sent},
            "items": items,
        })
    session.commit()
    return {"evaluated_at_dhaka": to_dhaka_iso(now), "rules": reports, "letter_ids": letter_ids}
