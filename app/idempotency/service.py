"""Idempotent mobile actions (D-06, SRS-MOB-02, SRS-MOB-03).

The first request with a key runs the action and stores its status and body in
the same transaction as the action's own changes. A repeat with the same key
and the same request gets the stored answer back; the same key with a
different request gets 409 IDEMPOTENCY_KEY_REUSED.
"""

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.dependencies import CurrentUser
from app.core.errors import AppError, error_body
from app.idempotency import repository
from app.idempotency.models import IdempotencyRecord


def request_hash(method: str, path: str, body: bytes) -> str:
    """SHA-256 of the method, path and body; a reused key must match this hash."""
    digest = hashlib.sha256()
    for part in (method.upper().encode("utf-8"), path.encode("utf-8"), body):
        digest.update(len(part).to_bytes(8, "big"))
        digest.update(part)
    return digest.hexdigest()


@dataclass(frozen=True)
class StoredResponse:
    status_code: int
    body: dict[str, Any]
    replayed: bool = False


def _replay_or_conflict(record: IdempotencyRecord, req_hash: str) -> StoredResponse:
    if record.request_hash != req_hash:
        raise AppError("IDEMPOTENCY_KEY_REUSED", 409)
    return StoredResponse(record.status_code, json.loads(record.response_body), replayed=True)


def run_idempotent(
    session: Session,
    user: CurrentUser,
    key: str | None,
    req_hash: str,
    action: Callable[[], dict[str, Any]],
    now: datetime,
) -> StoredResponse:
    """Run action once per (user, key); store and replay its answer, success or error."""
    if not key:
        raise AppError("IDEMPOTENCY_KEY_REQUIRED", 400)
    existing = repository.get_record(session, user.user_id, key)
    if existing is not None:
        return _replay_or_conflict(existing, req_hash)

    try:
        status_code, body = 200, action()
    except AppError as error:
        # The error answer is stored too, with any change the action made on the way
        # (a blocked-start event), so a retry neither repeats nor double-counts it.
        status_code = error.status
        body = error_body(error.code, user.language, error.details, **error.values)

    session.add(IdempotencyRecord(
        company_id=user.company_id, user_id=user.user_id, key=key, request_hash=req_hash,
        status_code=status_code, response_body=json.dumps(body, ensure_ascii=False),
        created_at=now,
    ))
    try:
        session.commit()
    except IntegrityError:
        # Another request with the same key finished first: answer as that one did.
        session.rollback()
        record = repository.get_record(session, user.user_id, key)
        if record is None:
            raise
        return _replay_or_conflict(record, req_hash)
    return StoredResponse(status_code, body)
