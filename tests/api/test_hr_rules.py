"""US-06 and US-07: rules checked on save, dry run and run, each letter once per cool-down."""

from datetime import UTC, date, datetime

import pytest
from sqlalchemy import func, select

from app.hr.models import Letter, LetterRule, LetterTemplate
from app.trips.models import BlockedStartEvent
from tests.conftest import NOW, auth

RULES = "/api/v1/hr/rules"


@pytest.fixture
def template(db, tenant) -> LetterTemplate:
    return _template(db, tenant.company, "blocked-starts-warning")


def _template(db, company, key: str) -> LetterTemplate:
    template = LetterTemplate(
        company_id=company.id, key=key, updated_at=NOW,
        subject_en="Warning: {{fact_value}} blocked starts",
        body_en="Dear {{driver_name}}, {{fact_value}} blocked starts in {{window_days}} "
                "working days. {{company_name}}, {{letter_date}}",
        subject_bn="সতর্কতা: {{fact_value}}টি ট্রিপ শুরু আটকে গেছে",
        body_bn="প্রিয় {{driver_name}}, {{window_days}} কর্মদিবসে {{fact_value}}টি। "
                "{{company_name}}, {{letter_date}}",
    )
    db.add(template)
    db.commit()
    return template


def _rule_body(template, **changes) -> dict:
    body = {
        "name": "Blocked starts warning",
        "condition": {"fact": "blocked_starts", "op": ">=", "value": 3, "window_days": 10},
        "template_id": template.id,
        "cooldown_days": 30,
        "active": True,
    }
    return body | changes


def _save_rule(db, company, template, *, active=True, fact="blocked_starts", op=">=",
               value=3, window_days=10, cooldown_days=30, name="Rule") -> LetterRule:
    rule = LetterRule(company_id=company.id, template_id=template.id, name=name, fact=fact,
                      op=op, value=value, window_days=window_days,
                      cooldown_days=cooldown_days, active=active, created_at=NOW, updated_at=NOW)
    db.add(rule)
    db.commit()
    return rule


def _blocked_start(db, factory, company, driver, at: datetime) -> None:
    trip = factory.trip(company, driver=driver)
    db.add(BlockedStartEvent(company_id=company.id, driver_id=driver.id, trip_id=trip.id,
                             occurred_at=at, failures=["LICENCE_EXPIRED"]))
    db.commit()


def _letter(db, company, driver, template, rule, created_at: datetime,
            status="sent") -> Letter:
    letter = Letter(company_id=company.id, driver_id=driver.id, template_id=template.id,
                    rule_id=rule.id, language=driver.language, subject="s", body="b",
                    to_email=driver.email, status=status, attempts=1, created_at=created_at)
    db.add(letter)
    db.commit()
    return letter


def _count(db, model) -> int:
    return db.scalar(select(func.count()).select_from(model))


def _three_blocked_starts_this_week(db, factory, tenant) -> None:
    for moment in (datetime(2026, 12, 13, 6, 0, tzinfo=UTC),   # Sunday
                   datetime(2026, 12, 14, 2, 0, tzinfo=UTC),   # Monday
                   datetime(2026, 12, 14, 3, 0, tzinfo=UTC)):  # Monday
        _blocked_start(db, factory, tenant.company, tenant.driver, moment)


def _fields(response) -> list[str]:
    return [item["field"] for item in response.json()["details"]["fields"]]


# US-06: rules checked on save

def test_rule_blocked_starts_without_window_returns_422(client, tenant, template, db):
    """QA-29: 422 naming condition.window_days."""
    body = _rule_body(template, condition={"fact": "blocked_starts", "op": ">=", "value": 3})

    response = client.post(RULES, json=body, headers=auth(tenant.hr))

    assert response.status_code == 422
    assert _fields(response) == ["condition.window_days"]
    assert _count(db, LetterRule) == 0


def test_second_active_rule_for_same_template_returns_409(client, tenant, template, db):
    """QA-30: 409 RULE_CONFLICT naming the existing rule."""
    existing = _save_rule(db, tenant.company, template, name="First warning")

    response = client.post(RULES, json=_rule_body(template), headers=auth(tenant.hr))

    assert response.status_code == 409
    assert response.json()["code"] == "RULE_CONFLICT"
    assert response.json()["details"] == {"existing_rule_id": existing.id,
                                          "existing_rule_name": "First warning"}
    assert _count(db, LetterRule) == 1


def test_rule_licence_fact_with_window_returns_422(client, tenant, template):
    """QA-63: 422 naming condition.window_days."""
    body = _rule_body(template, condition={"fact": "licence_days_to_expiry", "op": "<=",
                                           "value": 30, "window_days": 10})

    response = client.post(RULES, json=body, headers=auth(tenant.hr))

    assert response.status_code == 422
    assert _fields(response) == ["condition.window_days"]


def test_rule_with_unknown_fact_or_operator_returns_422(client, tenant, template):
    """QA-64: 422 naming condition.fact or condition.op."""
    bad_fact = _rule_body(template, condition={"fact": "salary", "op": ">=", "value": 3,
                                               "window_days": 10})
    bad_op = _rule_body(template, condition={"fact": "blocked_starts", "op": "=>", "value": 3,
                                             "window_days": 10})

    fact_response = client.post(RULES, json=bad_fact, headers=auth(tenant.hr))
    op_response = client.post(RULES, json=bad_op, headers=auth(tenant.hr))

    assert fact_response.status_code == op_response.status_code == 422
    assert "condition.fact" in _fields(fact_response)
    assert _fields(op_response) == ["condition.op"]


def test_rule_cooldown_out_of_range_returns_422(client, tenant, template):
    """QA-65: 422 naming cooldown_days, for 0 and for 366."""
    for cooldown in (0, 366):
        response = client.post(RULES, json=_rule_body(template, cooldown_days=cooldown),
                               headers=auth(tenant.hr))

        assert response.status_code == 422
        assert _fields(response) == ["cooldown_days"]


def test_activate_second_rule_for_template_returns_409(client, tenant, template, db):
    """QA-67: 409 RULE_CONFLICT."""
    _save_rule(db, tenant.company, template, active=True)
    inactive = _save_rule(db, tenant.company, template, active=False)

    response = client.patch(f"{RULES}/{inactive.id}", json={"active": True},
                            headers=auth(tenant.hr))

    assert response.status_code == 409
    assert response.json()["code"] == "RULE_CONFLICT"


def test_new_rule_allowed_after_old_rule_deactivated(client, tenant, template, db):
    """QA-68: 201."""
    old = _save_rule(db, tenant.company, template, active=True)
    deactivated = client.patch(f"{RULES}/{old.id}", json={"active": False},
                               headers=auth(tenant.hr))

    response = client.post(RULES, json=_rule_body(template), headers=auth(tenant.hr))

    assert deactivated.status_code == 200
    assert deactivated.json()["active"] is False
    assert response.status_code == 201
    assert response.json()["summary"] == (
        "Drivers with 3 or more blocked trip starts in the last 10 working days get letter "
        "'blocked-starts-warning'; cool-down 30 working days")


# US-07: dry run and run

def test_dry_run_reports_send_with_bangla_preview_and_stores_nothing(client, tenant, template,
                                                                    factory, db):
    """QA-31: summary in plain words; Karim send, fact 3, Bangla preview; no letter stored."""
    rule = _save_rule(db, tenant.company, template)
    _three_blocked_starts_this_week(db, factory, tenant)

    response = client.post(f"{RULES}/{rule.id}/dry-run", headers=auth(tenant.hr))

    assert response.status_code == 200
    report = response.json()
    assert report["rule_summary"] == (
        "Drivers with 3 or more blocked trip starts in the last 10 working days get letter "
        "'blocked-starts-warning'; cool-down 30 working days")
    assert report["evaluated_at_dhaka"] == "2026-12-14T10:00:00+06:00"
    assert report["totals"]["would_send"] == 1
    [item] = report["items"]
    assert (item["driver_id"], item["fact_value"], item["decision"], item["language"]) == (
        tenant.driver.id, 3, "send", "bn")
    assert item["preview"]["subject"] == "সতর্কতা: ৩টি ট্রিপ শুরু আটকে গেছে"
    assert item["preview"]["body"] == (
        "প্রিয় Abdul Karim, ১০ কর্মদিবসে ৩টি। Acme Logistics, ২০২৬-১২-১৪")
    assert _count(db, Letter) == 0


def test_run_queues_one_letter_in_driver_language(client, tenant, template, factory, db):
    """QA-32: one pending Bangla letter; letter id in report."""
    _save_rule(db, tenant.company, template)
    _three_blocked_starts_this_week(db, factory, tenant)

    response = client.post(f"{RULES}/run", headers=auth(tenant.hr))

    assert response.status_code == 200
    report = response.json()
    letter = db.scalar(select(Letter))
    assert _count(db, Letter) == 1
    assert (letter.driver_id, letter.status, letter.language) == (tenant.driver.id, "pending", "bn")
    assert letter.subject == "সতর্কতা: ৩টি ট্রিপ শুরু আটকে গেছে"
    assert letter.to_email == tenant.driver.email
    assert report["letter_ids"] == [letter.id]
    [item] = report["rules"][0]["items"]
    assert (item["decision"], item["letter_id"]) == ("sent_to_outbox", letter.id)


def test_run_skips_driver_inside_cool_down(client, tenant, template, factory, db, clock):
    """QA-33: skipped; reason names 2027-01-25; no new letter."""
    rule = _save_rule(db, tenant.company, template, fact="licence_days_to_expiry", op="<=",
                      value=60, window_days=None)
    tenant.driver.licence_expiry = date(2027, 1, 10)
    db.commit()
    _letter(db, tenant.company, tenant.driver, template, rule, NOW)  # sent on 2026-12-14
    clock.moment = datetime(2026, 12, 20, 4, 0, tzinfo=UTC)

    response = client.post(f"{RULES}/run", headers=auth(tenant.hr, now=clock.moment))

    [item] = response.json()["rules"][0]["items"]
    assert item["decision"] == "skipped"
    assert item["reason"] == "cool-down: next letter possible on 2027-01-25"
    assert _count(db, Letter) == 1


def test_blocked_starts_window_counts_working_days(client, tenant, template, factory, db, clock):
    """QA-34: fact value 2 (Thursday and Saturday count; Wednesday is outside)."""
    for moment in (datetime(2026, 12, 16, 6, 0, tzinfo=UTC),   # Wednesday
                   datetime(2026, 12, 17, 6, 0, tzinfo=UTC),   # Thursday
                   datetime(2026, 12, 19, 6, 0, tzinfo=UTC)):  # Saturday
        _blocked_start(db, factory, tenant.company, tenant.driver, moment)
    clock.moment = datetime(2026, 12, 20, 4, 0, tzinfo=UTC)  # Sunday
    body = _rule_body(template, condition={"fact": "blocked_starts", "op": ">=", "value": 1,
                                           "window_days": 2})

    response = client.post(f"{RULES}/dry-run", json=body,
                           headers=auth(tenant.hr, now=clock.moment))

    [item] = response.json()["items"]
    assert item["fact_value"] == 2


def test_dry_run_of_unsaved_rule_saves_nothing(client, tenant, template, factory, db):
    """QA-35: report returned; rule and letter counts unchanged."""
    _three_blocked_starts_this_week(db, factory, tenant)

    response = client.post(f"{RULES}/dry-run", json=_rule_body(template),
                           headers=auth(tenant.hr))

    assert response.status_code == 200
    assert response.json()["rule_id"] is None
    assert response.json()["totals"]["would_send"] == 1
    assert _count(db, LetterRule) == 0
    assert _count(db, Letter) == 0


def test_recreated_rule_does_not_reset_cool_down(client, tenant, template, factory, db):
    """QA-70: driver still skipped."""
    old = _save_rule(db, tenant.company, template, active=False, name="Old")
    _letter(db, tenant.company, tenant.driver, template, old, NOW)
    _save_rule(db, tenant.company, template, active=True, name="Re-created")
    _three_blocked_starts_this_week(db, factory, tenant)

    response = client.post(f"{RULES}/run", headers=auth(tenant.hr))

    [item] = response.json()["rules"][0]["items"]
    assert item["decision"] == "skipped"
    assert item["reason"].startswith("cool-down")
    assert _count(db, Letter) == 1


def test_failed_letter_counts_for_cool_down(client, tenant, template, factory, db):
    """QA-71: driver skipped."""
    rule = _save_rule(db, tenant.company, template)
    _letter(db, tenant.company, tenant.driver, template, rule, NOW, status="failed")
    _three_blocked_starts_this_week(db, factory, tenant)

    response = client.post(f"{RULES}/run", headers=auth(tenant.hr))

    [item] = response.json()["rules"][0]["items"]
    assert item["decision"] == "skipped"
    assert _count(db, Letter) == 1


def test_rules_with_different_templates_both_queue_letters(client, tenant, template, factory,
                                                          db):
    """QA-72: two letters for the driver."""
    licence_template = _template(db, tenant.company, "licence-expiry-warning")
    _save_rule(db, tenant.company, template)
    _save_rule(db, tenant.company, licence_template, fact="licence_days_to_expiry", op="<=",
               value=365, window_days=None)
    _three_blocked_starts_this_week(db, factory, tenant)

    response = client.post(f"{RULES}/run", headers=auth(tenant.hr))

    assert len(response.json()["letter_ids"]) == 2
    letters = db.scalars(select(Letter).where(Letter.driver_id == tenant.driver.id)).all()
    assert {letter.template_id for letter in letters} == {template.id, licence_template.id}


def test_run_ignores_inactive_rules(client, tenant, template, factory, db):
    """QA-73: no letter from the inactive rule."""
    _save_rule(db, tenant.company, template, active=False)
    _three_blocked_starts_this_week(db, factory, tenant)

    response = client.post(f"{RULES}/run", headers=auth(tenant.hr))

    assert response.json()["rules"] == []
    assert _count(db, Letter) == 0


def test_second_run_same_day_queues_nothing(client, tenant, template, factory, db):
    """QA-74: second report all skipped; letter count unchanged."""
    _save_rule(db, tenant.company, template)
    _three_blocked_starts_this_week(db, factory, tenant)
    first = client.post(f"{RULES}/run", headers=auth(tenant.hr))

    second = client.post(f"{RULES}/run", headers=auth(tenant.hr))

    assert len(first.json()["letter_ids"]) == 1
    assert second.json()["letter_ids"] == []
    totals = second.json()["rules"][0]["totals"]
    assert (totals["sent_to_outbox"], totals["skipped"]) == (0, 1)
    assert _count(db, Letter) == 1


def test_run_evaluates_only_callers_company(client, tenant, other_tenant, template, factory, db):
    """QA-75: no letters for company B drivers."""
    other_template = _template(db, other_tenant.company, "blocked-starts-warning")
    _save_rule(db, tenant.company, template)
    _save_rule(db, other_tenant.company, other_template)
    for moment in (datetime(2026, 12, 13, 6, 0, tzinfo=UTC),
                   datetime(2026, 12, 14, 2, 0, tzinfo=UTC),
                   datetime(2026, 12, 14, 3, 0, tzinfo=UTC)):
        _blocked_start(db, factory, other_tenant.company, other_tenant.driver, moment)

    response = client.post(f"{RULES}/run", headers=auth(tenant.hr))

    assert response.json()["letter_ids"] == []
    assert response.json()["rules"][0]["totals"]["drivers_checked"] == 1
    assert _count(db, Letter) == 0
