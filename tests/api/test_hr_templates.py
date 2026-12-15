"""US-06: bilingual templates checked on save."""

from sqlalchemy import func, select

from app.hr.models import LetterTemplate
from tests.conftest import auth

TEMPLATES = "/api/v1/hr/templates"

TEMPLATE = {
    "key": "blocked-starts-warning",
    "subject_en": "Warning for {{driver_name}}",
    "body_en": "You had {{fact_value}} blocked trip starts.",
    "subject_bn": "{{driver_name}}-এর জন্য সতর্কতা",
    "body_bn": "আপনার {{fact_value}}টি ট্রিপ শুরু আটকে গেছে।",
}


def _count(db) -> int:
    return db.scalar(select(func.count()).select_from(LetterTemplate))


def test_create_bilingual_template_returns_201(client, tenant):
    """QA-26: 201."""
    response = client.post(TEMPLATES, json=TEMPLATE, headers=auth(tenant.hr))

    assert response.status_code == 201
    body = response.json()
    assert body["key"] == "blocked-starts-warning"
    assert body["body_bn"] == TEMPLATE["body_bn"]
    assert body["company_id"] == tenant.company.id
    assert body["updated_at"] == "2026-12-14T10:00:00+06:00"


def test_template_with_unknown_placeholder_returns_422(client, tenant, db):
    """QA-27: 422 TEMPLATE_INVALID naming body_bn and salary; not saved."""
    body = TEMPLATE | {"body_bn": "আপনার বেতন {{salary}}"}

    response = client.post(TEMPLATES, json=body, headers=auth(tenant.hr))

    assert response.status_code == 422
    assert response.json()["code"] == "TEMPLATE_INVALID"
    assert response.json()["details"]["problems"] == [
        {"field": "body_bn", "problem": "unknown_placeholder", "placeholder": "salary"}]
    assert _count(db) == 0


def test_template_without_bangla_body_returns_422(client, tenant, db):
    """QA-28: 422 naming body_bn."""
    body = {k: v for k, v in TEMPLATE.items() if k != "body_bn"}

    response = client.post(TEMPLATES, json=body, headers=auth(tenant.hr))

    assert response.status_code == 422
    assert [f["field"] for f in response.json()["details"]["fields"]] == ["body_bn"]
    assert _count(db) == 0


def test_template_with_unbalanced_braces_returns_422(client, tenant, db):
    """QA-66: 422 TEMPLATE_INVALID."""
    body = TEMPLATE | {"body_en": "Dear {{driver_name}, see you"}

    response = client.post(TEMPLATES, json=body, headers=auth(tenant.hr))

    assert response.status_code == 422
    assert response.json()["code"] == "TEMPLATE_INVALID"
    assert response.json()["details"]["problems"] == [
        {"field": "body_en", "problem": "unbalanced_braces"}]
    assert _count(db) == 0


def test_staff_roles_cannot_use_each_others_routes(client, tenant):
    """QA-60: 403 both ways."""
    hr_on_fleet = client.get("/api/v1/trucks", headers=auth(tenant.hr))
    hr_on_trips = client.get("/api/v1/trips", headers=auth(tenant.hr))
    manager_on_hr = client.get(TEMPLATES, headers=auth(tenant.manager))
    manager_creating = client.post(TEMPLATES, json=TEMPLATE, headers=auth(tenant.manager))

    for response in (hr_on_fleet, hr_on_trips, manager_on_hr, manager_creating):
        assert response.status_code == 403
        assert response.json()["code"] == "FORBIDDEN"
