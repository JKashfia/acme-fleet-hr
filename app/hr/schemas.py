"""HR bodies: templates (SRS-TPL-01). Rules and letters are added in later steps."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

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
