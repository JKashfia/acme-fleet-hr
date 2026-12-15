"""HR bodies: templates (SRS-TPL-01), rules (D-02) and rule reports (SRS-RUL-05/06)."""

from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationInfo,
    field_validator,
)

from app.core.schemas import DhakaDateTime

TemplateKey = Annotated[str, StringConstraints(
    strip_whitespace=True, min_length=1, max_length=100, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")]
Subject = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
Body = Annotated[str, StringConstraints(min_length=1, max_length=10000)]

_TEMPLATE_EXAMPLE = {
    "key": "blocked-starts-warning",
    "subject_en": "Warning: {{fact_value}} blocked trip starts",
    "body_en": "Dear {{driver_name}},\n\nYou had {{fact_value}} blocked trip starts in the "
               "last {{window_days}} working days. Please renew your documents.\n\n"
               "{{company_name}}, {{letter_date}}",
    "subject_bn": "সতর্কতা: {{fact_value}}টি ট্রিপ শুরু আটকে গেছে",
    "body_bn": "প্রিয় {{driver_name}},\n\nগত {{window_days}} কর্মদিবসে আপনার "
               "{{fact_value}}টি ট্রিপ শুরু আটকে গেছে। অনুগ্রহ করে কাগজপত্র নবায়ন করুন।\n\n"
               "{{company_name}}, {{letter_date}}",
}


class TemplateCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [_TEMPLATE_EXAMPLE]})

    key: TemplateKey
    subject_en: Subject
    body_en: Body
    subject_bn: Subject
    body_bn: Body


class TemplateUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "subject_en": "Final warning: {{fact_value}} blocked trip starts"}]})

    # A field may be left out, but not set to null.
    key: TemplateKey = Field(default=None)
    subject_en: Subject = Field(default=None)
    body_en: Body = Field(default=None)
    subject_bn: Subject = Field(default=None)
    body_bn: Body = Field(default=None)


class TemplateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, json_schema_extra={"examples": [{
        "id": 1, "company_id": 1, **_TEMPLATE_EXAMPLE,
        "updated_at": "2026-12-14T10:00:00+06:00"}]})

    id: int
    company_id: int
    key: str
    subject_en: str
    body_en: str
    subject_bn: str
    body_bn: str
    updated_at: DhakaDateTime


# Rules (D-02, SRS-RUL-01)

Fact = Literal["licence_days_to_expiry", "blocked_starts"]
Operator = Literal["<", "<=", ">", ">=", "=="]


class RuleCondition(BaseModel):
    """What a rule checks. window_days is required for blocked_starts and not allowed
    for licence_days_to_expiry; errors name condition.window_days."""

    fact: Fact
    op: Operator
    value: int = Field(ge=-3650, le=3650)
    window_days: int | None = Field(default=None, ge=1, le=365, validate_default=True,
                                    description="Working days; blocked_starts only")

    @field_validator("window_days")
    @classmethod
    def _window_matches_fact(cls, window_days: int | None, info: ValidationInfo) -> int | None:
        fact = info.data.get("fact")
        if fact == "blocked_starts" and window_days is None:
            raise ValueError("window_days is required for blocked_starts")
        if fact == "licence_days_to_expiry" and window_days is not None:
            raise ValueError("window_days is not allowed for licence_days_to_expiry")
        return window_days


RuleName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Cooldown = Annotated[int, Field(ge=1, le=365, description="Working days")]

_RULE_EXAMPLE = {
    "name": "Blocked starts warning",
    "condition": {"fact": "blocked_starts", "op": ">=", "value": 3, "window_days": 10},
    "template_id": 1,
    "cooldown_days": 30,
    "active": True,
}


class RuleCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [_RULE_EXAMPLE]})

    name: RuleName
    condition: RuleCondition
    template_id: int
    cooldown_days: Cooldown = 30
    active: bool = True


class RuleUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"active": False}]})

    # A field may be left out, but not set to null; a condition is replaced whole.
    name: RuleName = Field(default=None)
    condition: RuleCondition = Field(default=None)
    template_id: int = Field(default=None)
    cooldown_days: Cooldown = Field(default=None)
    active: bool = Field(default=None)


class RuleOut(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "id": 4, "company_id": 1, **_RULE_EXAMPLE,
        "summary": "Drivers with 3 or more blocked trip starts in the last 10 working days "
                   "get letter 'blocked-starts-warning'; cool-down 30 working days",
        "created_at": "2026-12-14T10:00:00+06:00", "updated_at": "2026-12-14T10:00:00+06:00",
    }]})

    id: int
    company_id: int
    name: str
    condition: RuleCondition
    template_id: int
    cooldown_days: int
    active: bool
    summary: str
    created_at: DhakaDateTime
    updated_at: DhakaDateTime


# Dry run and run reports (SRS-RUL-05, SRS-RUL-06)

class Preview(BaseModel):
    subject: str
    body: str


class ReportItem(BaseModel):
    driver_id: int
    driver_name: str
    language: Literal["en", "bn"]
    fact_value: int
    decision: Literal["send", "skip", "sent_to_outbox", "skipped"]
    reason: str
    preview: Preview
    letter_id: int | None = None


class DryRunTotals(BaseModel):
    drivers_checked: int
    matched: int
    would_send: int
    would_skip: int


class DryRunReport(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "rule_id": 4,
        "rule_summary": "Drivers with 3 or more blocked trip starts in the last 10 working "
                        "days get letter 'blocked-starts-warning'; cool-down 30 working days",
        "evaluated_at_dhaka": "2026-12-14T10:00:00+06:00",
        "totals": {"drivers_checked": 110, "matched": 1, "would_send": 1, "would_skip": 0},
        "items": [{
            "driver_id": 7, "driver_name": "আবদুল করিম", "language": "bn", "fact_value": 3,
            "decision": "send", "reason": "condition met",
            "preview": {"subject": "সতর্কতা: ৩টি ট্রিপ শুরু আটকে গেছে",
                        "body": "প্রিয় আবদুল করিম, ..."},
            "letter_id": None,
        }],
    }]})

    rule_id: int | None
    rule_summary: str
    evaluated_at_dhaka: str
    totals: DryRunTotals
    items: list[ReportItem]


class RunTotals(BaseModel):
    drivers_checked: int
    matched: int
    sent_to_outbox: int
    skipped: int


class RuleRunReport(BaseModel):
    rule_id: int
    rule_summary: str
    totals: RunTotals
    items: list[ReportItem]


class RunReport(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "evaluated_at_dhaka": "2026-12-14T10:00:00+06:00",
        "rules": [{
            "rule_id": 4,
            "rule_summary": "Drivers with 3 or more blocked trip starts in the last 10 "
                            "working days get letter 'blocked-starts-warning'; "
                            "cool-down 30 working days",
            "totals": {"drivers_checked": 110, "matched": 1, "sent_to_outbox": 1, "skipped": 0},
            "items": [{
                "driver_id": 7, "driver_name": "আবদুল করিম", "language": "bn", "fact_value": 3,
                "decision": "sent_to_outbox", "reason": "condition met",
                "preview": {"subject": "সতর্কতা: ৩টি ট্রিপ শুরু আটকে গেছে",
                            "body": "প্রিয় আবদুল করিম, ..."},
                "letter_id": 15,
            }],
        }],
        "letter_ids": [15],
    }]})

    evaluated_at_dhaka: str
    rules: list[RuleRunReport]
    letter_ids: list[int]


# Letters and outbox (SRS-OUT-01, SRS-OUT-02)

LetterStatus = Literal["pending", "sent", "failed"]


class LetterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, json_schema_extra={"examples": [{
        "id": 15, "company_id": 1, "driver_id": 7, "template_id": 1, "rule_id": 4,
        "language": "bn", "subject": "সতর্কতা: ৩টি ট্রিপ শুরু আটকে গেছে",
        "body": "প্রিয় আবদুল করিম, ...", "to_email": "karim@example.com", "status": "failed",
        "attempts": 5, "next_attempt_at": None,
        "last_error": "MailError: Mail sending is switched off (MAIL_FAIL_MODE=always)",
        "created_at": "2026-12-14T10:00:00+06:00", "sent_at": None,
    }]})

    id: int
    company_id: int
    driver_id: int
    template_id: int
    rule_id: int
    language: Literal["en", "bn"]
    subject: str
    body: str
    to_email: str
    status: LetterStatus
    attempts: int
    next_attempt_at: DhakaDateTime | None
    last_error: str | None
    created_at: DhakaDateTime
    sent_at: DhakaDateTime | None


class OutboxResult(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [
        {"sent": 12, "retry_scheduled": 1, "failed": 0}]})

    sent: int
    retry_scheduled: int
    failed: int
