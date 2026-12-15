"""Database access for idempotency records, stored per (user, key)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.idempotency.models import IdempotencyRecord


def get_record(session: Session, user_id: int, key: str) -> IdempotencyRecord | None:
    return session.scalar(
        select(IdempotencyRecord).where(
            IdempotencyRecord.user_id == user_id, IdempotencyRecord.key == key))
