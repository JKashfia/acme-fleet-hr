"""US-08: letters sent in the driver's language and retried when mail fails."""

from datetime import datetime, timedelta
from email import message_from_bytes
from email.policy import default as default_policy

import pytest
from sqlalchemy import select

from app.hr.mail import EmlFileMailSender, get_mail_sender
from app.hr.models import Letter, LetterRule, LetterTemplate
from tests.conftest import NOW, auth

LETTERS = "/api/v1/hr/letters"
PROCESS = "/api/v1/hr/outbox/process"


@pytest.fixture
def template(db, tenant) -> LetterTemplate:
    template = LetterTemplate(
        company_id=tenant.company.id, key="licence-expiry-warning", updated_at=NOW,
        subject_en="Licence {{licence_number}} expires {{licence_expiry}}",
        body_en="Dear {{driver_name}}, please renew your licence. {{company_name}}",
        subject_bn="লাইসেন্স {{licence_number}} মেয়াদ শেষ {{licence_expiry}}",
        body_bn="প্রিয় {{driver_name}}, অনুগ্রহ করে লাইসেন্স নবায়ন করুন। {{company_name}}",
    )
    db.add(template)
    db.commit()
    return template


@pytest.fixture
def rule(db, tenant, template) -> LetterRule:
    rule = LetterRule(company_id=tenant.company.id, template_id=template.id, name="Licence",
                      fact="licence_days_to_expiry", op="<=", value=365, window_days=None,
                      cooldown_days=30, active=True, created_at=NOW, updated_at=NOW)
    db.add(rule)
    db.commit()
    return rule


def _letter(db, company, driver, template, rule, *, status="pending", attempts=0,
            next_attempt_at=NOW, subject="সতর্কতা", body="প্রিয় করিম", last_error=None) -> Letter:
    letter = Letter(company_id=company.id, driver_id=driver.id, template_id=template.id,
                    rule_id=rule.id, language=driver.language, subject=subject, body=body,
                    to_email=driver.email, status=status, attempts=attempts,
                    next_attempt_at=next_attempt_at, last_error=last_error, created_at=NOW)
    db.add(letter)
    db.commit()
    return letter


def _reload(db, letter) -> Letter:
    db.expire_all()
    return db.get(Letter, letter.id)


def test_process_outbox_sends_bangla_letter_as_utf8_eml(client, app, tenant, template, rule, db,
                                                        tmp_path):
    """QA-36: status sent; .eml decodes as UTF-8 with the same Bangla text."""
    app.dependency_overrides[get_mail_sender] = lambda: EmlFileMailSender(tmp_path)
    subject = "সতর্কতা: লাইসেন্সের মেয়াদ শেষ হচ্ছে"
    body = "প্রিয় আবদুল করিম,\nঅনুগ্রহ করে ২০২৬-১২-২০ তারিখের আগে লাইসেন্স নবায়ন করুন।"
    letter = _letter(db, tenant.company, tenant.driver, template, rule, subject=subject,
                     body=body)

    response = client.post(PROCESS, headers=auth(tenant.hr))

    assert response.json() == {"sent": 1, "retry_scheduled": 0, "failed": 0}
    saved = _reload(db, letter)
    assert (saved.status, saved.attempts, saved.sent_at) == ("sent", 1, NOW)
    [eml] = list(tmp_path.glob("*.eml"))
    raw = eml.read_bytes()
    # Raw UTF-8 bytes, not encoded words; mail line endings are CRLF.
    assert subject.encode("utf-8") in raw
    assert body.replace("\n", "\r\n").encode("utf-8") in raw
    message = message_from_bytes(raw, policy=default_policy)
    assert message["Subject"] == subject
    assert message["To"] == tenant.driver.email
    assert message.get_content().replace("\r\n", "\n").rstrip("\n") == body


def test_failed_send_schedules_retry_after_one_minute(client, tenant, template, rule, db, mail):
    """QA-37: pending; attempts 1; next attempt +1 minute; last_error set."""
    mail.fail = True
    letter = _letter(db, tenant.company, tenant.driver, template, rule)

    response = client.post(PROCESS, headers=auth(tenant.hr))

    assert response.json() == {"sent": 0, "retry_scheduled": 1, "failed": 0}
    saved = _reload(db, letter)
    assert (saved.status, saved.attempts) == ("pending", 1)
    assert saved.next_attempt_at == NOW + timedelta(minutes=1)
    assert saved.last_error == "OSError: fake mail failure"


def test_fifth_failed_send_marks_letter_failed(client, tenant, template, rule, db, mail):
    """QA-38: status failed; attempts 5."""
    mail.fail = True
    letter = _letter(db, tenant.company, tenant.driver, template, rule, attempts=4)

    response = client.post(PROCESS, headers=auth(tenant.hr))

    assert response.json() == {"sent": 0, "retry_scheduled": 0, "failed": 1}
    saved = _reload(db, letter)
    assert (saved.status, saved.attempts, saved.next_attempt_at) == ("failed", 5, None)


def test_list_failed_letters_filtered_by_status(client, tenant, template, rule, db):
    """QA-39: exactly the two failed letters, with their last error."""
    failed = [_letter(db, tenant.company, tenant.driver, template, rule, status="failed",
                      attempts=5, next_attempt_at=None, last_error="MailError: down")
              for _ in range(2)]
    for _ in range(3):
        _letter(db, tenant.company, tenant.driver, template, rule, status="sent", attempts=1)

    response = client.get(LETTERS, params={"status": "failed"}, headers=auth(tenant.hr))

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert sorted(item["id"] for item in body["items"]) == sorted(f.id for f in failed)
    assert all(item["last_error"] == "MailError: down" for item in body["items"])


def test_retry_failed_letter_sends_it(client, tenant, template, rule, db, mail):
    """QA-40: pending with attempts 0, then sent."""
    letter = _letter(db, tenant.company, tenant.driver, template, rule, status="failed",
                     attempts=5, next_attempt_at=None)

    retried = client.post(f"{LETTERS}/{letter.id}/retry", headers=auth(tenant.hr))
    processed = client.post(PROCESS, headers=auth(tenant.hr))

    assert retried.status_code == 200
    assert (retried.json()["status"], retried.json()["attempts"]) == ("pending", 0)
    assert processed.json()["sent"] == 1
    assert _reload(db, letter).status == "sent"
    assert len(mail.sent) == 1


def test_letters_list_is_company_scoped(client, tenant, other_tenant, template, rule, db):
    """QA-62: no foreign letters."""
    mine = _letter(db, tenant.company, tenant.driver, template, rule)
    _letter(db, other_tenant.company, other_tenant.driver, template, rule)

    response = client.get(LETTERS, headers=auth(tenant.hr))

    assert [item["id"] for item in response.json()["items"]] == [mine.id]


def test_retry_backoff_is_5_15_60_minutes(client, tenant, template, rule, db, mail, clock):
    """QA-76: next attempt +5, +15, +60 minutes after attempts 2, 3 and 4."""
    mail.fail = True
    letter = _letter(db, tenant.company, tenant.driver, template, rule, attempts=1)
    waits = []
    for _ in range(3):
        client.post(PROCESS, headers=auth(tenant.hr, now=clock.moment))
        saved = _reload(db, letter)
        waits.append(saved.next_attempt_at - clock.moment)
        clock.moment = saved.next_attempt_at  # come back exactly when it is due

    assert waits == [timedelta(minutes=5), timedelta(minutes=15), timedelta(minutes=60)]
    assert _reload(db, letter).attempts == 4


def test_process_outbox_skips_letters_not_due(client, tenant, template, rule, db, mail):
    """QA-77: status and attempts unchanged."""
    later = NOW + timedelta(minutes=5)
    letter = _letter(db, tenant.company, tenant.driver, template, rule, attempts=1,
                     next_attempt_at=later)

    response = client.post(PROCESS, headers=auth(tenant.hr))

    assert response.json() == {"sent": 0, "retry_scheduled": 0, "failed": 0}
    saved = _reload(db, letter)
    assert (saved.status, saved.attempts, saved.next_attempt_at) == ("pending", 1, later)
    assert mail.sent == []


def test_letter_rendered_in_english_for_en_driver(client, tenant, template, rule, factory, db):
    """QA-78: English subject and body."""
    tenant.driver.licence_expiry = datetime(2030, 1, 1).date()  # Karim (bn) does not match
    db.commit()
    rahim = factory.driver(tenant.company, full_name="Rahim Ahmed", language="en",
                           licence_number="DK-777", licence_expiry=datetime(2027, 1, 5).date())

    client.post("/api/v1/hr/rules/run", headers=auth(tenant.hr))

    letter = db.scalar(select(Letter).where(Letter.driver_id == rahim.id))
    assert letter.language == "en"
    assert letter.subject == "Licence DK-777 expires 2027-01-05"
    assert letter.body == "Dear Rahim Ahmed, please renew your licence. Acme Logistics"


def test_template_edit_does_not_change_queued_letter(client, tenant, template, rule, db):
    """QA-79: letter text unchanged."""
    client.post("/api/v1/hr/rules/run", headers=auth(tenant.hr))
    letter = db.scalar(select(Letter))
    before = (letter.subject, letter.body)

    edited = client.patch(f"/api/v1/hr/templates/{template.id}",
                          json={"body_bn": "নতুন লেখা {{driver_name}}"}, headers=auth(tenant.hr))

    assert edited.status_code == 200
    after = _reload(db, letter)
    assert (after.subject, after.body) == before
    assert "নতুন লেখা" not in after.body


def test_retry_of_letter_that_has_not_failed_returns_422(client, tenant, template, rule, db):
    """SRS-OUT-04: only a failed letter can be retried."""
    letter = _letter(db, tenant.company, tenant.driver, template, rule, status="sent")

    response = client.post(f"{LETTERS}/{letter.id}/retry", headers=auth(tenant.hr))

    assert response.status_code == 422
    assert [f["field"] for f in response.json()["details"]["fields"]] == ["status"]
    assert _reload(db, letter).status == "sent"
