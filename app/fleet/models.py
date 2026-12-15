"""Trucks and drivers with their document expiry dates (Dhaka calendar dates)."""

from datetime import date

from sqlalchemy import CheckConstraint, Date, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

LANGUAGES = ("en", "bn")


class Truck(Base):
    __tablename__ = "trucks"
    __table_args__ = (
        UniqueConstraint("company_id", "plate_number", name="uq_trucks_company_plate"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    plate_number: Mapped[str] = mapped_column(String(40))
    registration_expiry: Mapped[date] = mapped_column(Date)
    insurance_expiry: Mapped[date] = mapped_column(Date)


class Driver(Base):
    __tablename__ = "drivers"
    __table_args__ = (
        UniqueConstraint("company_id", "licence_number", name="uq_drivers_company_licence"),
        CheckConstraint("language IN ('en', 'bn')", name="ck_drivers_language"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    full_name: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str] = mapped_column(String(30))
    email: Mapped[str] = mapped_column(String(254))
    language: Mapped[str] = mapped_column(String(2))
    licence_number: Mapped[str] = mapped_column(String(40))
    licence_expiry: Mapped[date] = mapped_column(Date)
