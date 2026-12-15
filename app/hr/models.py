"""Letter templates, rules and letters (the outbox)."""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime

FACTS = ("licence_days_to_expiry", "blocked_starts")
OPERATORS = ("<", "<=", ">", ">=", "==")
LETTER_STATUSES = ("pending", "sent", "failed")


class LetterTemplate(Base):
    __tablename__ = "letter_templates"
    __table_args__ = (UniqueConstraint("company_id", "key", name="uq_templates_company_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    key: Mapped[str] = mapped_column(String(100))
    subject_en: Mapped[str] = mapped_column(String(300))
    body_en: Mapped[str] = mapped_column(Text)
    subject_bn: Mapped[str] = mapped_column(String(300))
    body_bn: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)


class LetterRule(Base):
    __tablename__ = "letter_rules"
    __table_args__ = (
        CheckConstraint(
            "fact IN ('licence_days_to_expiry', 'blocked_starts')", name="ck_rules_fact"
        ),
        CheckConstraint("op IN ('<', '<=', '>', '>=', '==')", name="ck_rules_op"),
        CheckConstraint("cooldown_days BETWEEN 1 AND 365", name="ck_rules_cooldown"),
        # D-03: at most one active rule per (company, template); the service answers 409 first.
        Index(
            "uq_rules_one_active_per_template", "company_id", "template_id",
            unique=True, sqlite_where=text("active = 1"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    template_id: Mapped[int] = mapped_column(ForeignKey("letter_templates.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    fact: Mapped[str] = mapped_column(String(40))
    op: Mapped[str] = mapped_column(String(2))
    value: Mapped[int] = mapped_column(Integer)
    window_days: Mapped[int | None] = mapped_column(Integer)
    cooldown_days: Mapped[int] = mapped_column(Integer, default=30)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime)


class Letter(Base):
    __tablename__ = "letters"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'sent', 'failed')", name="ck_letters_status"),
        CheckConstraint("language IN ('en', 'bn')", name="ck_letters_language"),
        # D-04: cool-down lookup by company + driver + template.
        Index("ix_letters_cooldown", "company_id", "driver_id", "template_id", "created_at"),
        # Outbox: due pending letters.
        Index("ix_letters_due", "status", "next_attempt_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"))
    driver_id: Mapped[int] = mapped_column(ForeignKey("drivers.id"), index=True)
    template_id: Mapped[int] = mapped_column(ForeignKey("letter_templates.id"))
    rule_id: Mapped[int] = mapped_column(ForeignKey("letter_rules.id"), index=True)
    language: Mapped[str] = mapped_column(String(2))
    subject: Mapped[str] = mapped_column(String(300))
    body: Mapped[str] = mapped_column(Text)
    to_email: Mapped[str] = mapped_column(String(254))
    status: Mapped[str] = mapped_column(String(10), default="pending")
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    next_attempt_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    last_error: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    sent_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
