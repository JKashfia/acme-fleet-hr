"""Cross-cutting rules: logs, errors and the API document (NFR-11, FR-16, FR-33, SRS-DOC-01)."""

import json
import logging
from pathlib import Path

from app.core.clock import get_clock
from app.export_openapi import OUTPUT
from app.hr.models import Letter, LetterRule, LetterTemplate
from tests.conftest import NOW, PASSWORD, auth

ROOT = Path(__file__).resolve().parents[2]


def test_logs_hold_no_personal_data_or_tokens(client, tenant, factory, db, caplog):
    """QA-92: logs after login, trip start and letter send hold no secrets or personal data."""
    caplog.set_level(logging.DEBUG)
    driver = tenant.driver  # Abdul Karim
    trip = factory.trip(tenant.company, driver=driver)
    template = LetterTemplate(company_id=tenant.company.id, key="note", updated_at=NOW,
                              subject_en="s", body_en="b", subject_bn="স", body_bn="ব")
    db.add(template)
    db.commit()
    rule = LetterRule(company_id=tenant.company.id, template_id=template.id, name="r",
                      fact="licence_days_to_expiry", op="<=", value=1, window_days=None,
                      cooldown_days=30, active=False, created_at=NOW, updated_at=NOW)
    db.add(rule)
    db.commit()
    letter_text = "গোপন চিঠির লেখা: আপনার লাইসেন্স"
    db.add(Letter(company_id=tenant.company.id, driver_id=driver.id, template_id=template.id,
                  rule_id=rule.id, language="bn", subject=letter_text, body=letter_text,
                  to_email=driver.email, status="pending", attempts=0, next_attempt_at=NOW,
                  created_at=NOW))
    db.commit()

    login = client.post("/mobile/v1/auth/login",
                        json={"username": tenant.driver_user.username, "password": PASSWORD})
    token = login.json()["access_token"]
    started = client.post(f"/mobile/v1/trips/{trip.id}/start",
                          headers={"Authorization": f"Bearer {token}", "Idempotency-Key": "K1"})
    sent = client.post("/api/v1/hr/outbox/process", headers=auth(tenant.hr))

    assert (login.status_code, started.status_code, sent.json()["sent"]) == (200, 200, 1)
    logs = caplog.text
    assert "path=/mobile/v1/trips/{trip_id}/start status=200" in logs
    assert f"user_id={tenant.driver_user.id} company_id={tenant.company.id}" in logs
    for secret in (PASSWORD, token, tenant.driver_user.username, driver.full_name,
                   driver.email, driver.phone, driver.licence_number, letter_text):
        assert secret not in logs, f"log contains {secret!r}"


def test_unexpected_error_returns_500_without_trace(client_no_raise, app, tenant, caplog):
    """QA-93: 500 INTERNAL_ERROR; body has no traceback text."""

    class BrokenClock:
        def now_utc(self):
            raise RuntimeError("database password is hunter2")

    app.dependency_overrides[get_clock] = BrokenClock
    caplog.set_level(logging.DEBUG)

    response = client_no_raise.get("/api/v1/trucks", headers=auth(tenant.manager))

    assert response.status_code == 500
    assert response.json() == {"code": "INTERNAL_ERROR",
                               "message": "Something went wrong. Please try again.",
                               "details": {}}
    for leak in ("Traceback", "RuntimeError", "hunter2", "File \""):
        assert leak not in response.text
    assert "hunter2" not in caplog.text
    assert "Unexpected error RuntimeError" in caplog.text


def test_committed_openapi_matches_app(app):
    """QA-94: docs/api/openapi.json equals app.openapi()."""
    assert OUTPUT == ROOT / "docs" / "api" / "openapi.json"
    assert len(OUTPUT.relative_to(ROOT).parts) - 1 <= 4  # at most four folders deep
    committed = json.loads(OUTPUT.read_text(encoding="utf-8"))

    assert committed == app.openapi(), "Run 'make openapi' (python -m app.export_openapi)"


def test_every_endpoint_has_openapi_examples(app):
    """QA-96: request example where there is a body; success and error response examples."""
    operations = [(method.upper(), path, operation)
                  for path, methods in app.openapi()["paths"].items()
                  for method, operation in methods.items()]
    missing = []
    for method, path, operation in operations:
        body = operation.get("requestBody", {}).get("content", {}).get("application/json")
        if body is not None and "example" not in body:
            missing.append(f"{method} {path}: request")
        examples = {status for status, response in operation["responses"].items()
                    if "example" in response.get("content", {}).get("application/json", {})}
        if not any(status.startswith("2") for status in examples):
            missing.append(f"{method} {path}: success response")
        if not any(status[0] in "45" for status in examples):
            missing.append(f"{method} {path}: error response")

    assert len(operations) == 31
    assert missing == []
