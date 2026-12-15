"""Trips and blocked start events (times in UTC, planned_date as a Dhaka date)."""

from datetime import date, datetime

from sqlalchemy import JSON, CheckConstraint, Date, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime

TRIP_STATUSES = ("assigned", "started", "completed", "cancelled")


class Trip(Base):
    __tablename__ = "trips"
    __table_args__ = (
        CheckConstraint(
            "status IN ('assigned', 'started', 'completed', 'cancelled')", name="ck_trips_status"
        ),
        Index("ix_trips_company_status", "company_id", "status"),
        Index("ix_trips_company_planned", "company_id", "planned_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"))
    truck_id: Mapped[int] = mapped_column(ForeignKey("trucks.id"), index=True)
    driver_id: Mapped[int] = mapped_column(ForeignKey("drivers.id"), index=True)
    origin: Mapped[str] = mapped_column(String(200))
    destination: Mapped[str] = mapped_column(String(200))
    planned_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="assigned")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    cancelled_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class BlockedStartEvent(Base):
    """One refused start of a trip; counted by the blocked_starts rule fact."""

    __tablename__ = "blocked_start_events"
    __table_args__ = (Index("ix_blocked_starts_driver_time", "driver_id", "occurred_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)
    driver_id: Mapped[int] = mapped_column(ForeignKey("drivers.id"))
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"), index=True)
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime)
    failures: Mapped[list[str]] = mapped_column(JSON)
