"""Versioned mobile API for drivers (/mobile/v1). Errors are in the driver's language."""

from collections.abc import Callable
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.auth import service as auth_service
from app.auth.dependencies import CurrentUser, driver_only
from app.auth.schemas import DriverLoginResponse, LoginRequest
from app.core.clock import ClockDep
from app.core.database import SessionDep
from app.core.errors import error_responses
from app.idempotency.service import request_hash, run_idempotent
from app.mobile import service
from app.mobile.schemas import MobileHome
from app.trips import service as trips_service
from app.trips.models import Trip
from app.trips.schemas import TripOut

router = APIRouter(prefix="/mobile/v1", tags=["Mobile"])

DriverUser = Annotated[CurrentUser, Depends(driver_only)]
IdempotencyKey = Annotated[str | None, Header(
    alias="Idempotency-Key", min_length=1, max_length=100,
    description="Unique per action; resend the same key when retrying the same request",
)]

_LOGIN_ERRORS = {401: ("AUTH_INVALID_CREDENTIALS", {})}
_ACTION_ERRORS = {
    409: ("IDEMPOTENCY_KEY_REUSED", {}),
    422: ("TRIP_BLOCKED", {"failures": [{
        "document": "driver_licence", "expiry_date": "2026-12-14", "code": "LICENCE_EXPIRED",
    }]}),
}
_REPLAY_HEADER = {"Idempotent-Replayed": {
    "description": "Present and true when this is the stored answer to an earlier request",
    "schema": {"type": "string", "enum": ["true"]},
}}


async def _raw_body(request: Request) -> bytes:
    return await request.body()


RawBody = Annotated[bytes, Depends(_raw_body)]


def _respond(request: Request, body: bytes, user: CurrentUser, key: str | None,
             session: Session, now: datetime, action: Callable[[], Trip]) -> JSONResponse:
    stored = run_idempotent(
        session, user, key, request_hash(request.method, request.url.path, body),
        lambda: TripOut.model_validate(action()).model_dump(mode="json"), now,
    )
    headers = {"Idempotent-Replayed": "true"} if stored.replayed else None
    return JSONResponse(stored.body, status_code=stored.status_code, headers=headers)


@router.post("/auth/login", response_model=DriverLoginResponse, summary="Driver login",
             description="Returns a bearer token, the driver id and the driver's language.",
             responses=error_responses(401, 422, examples=_LOGIN_ERRORS))
def login(body: LoginRequest, session: SessionDep, clock: ClockDep) -> DriverLoginResponse:
    return auth_service.login_driver(session, body.username, body.password, clock.now_utc())


@router.get("/me", response_model=MobileHome, summary="Driver home screen",
            description="Profile, licence status, assigned and started trips with each truck's "
                        "document status today, and today's date in Dhaka, in one call.",
            responses=error_responses(401, 403))
def me(user: DriverUser, session: SessionDep, clock: ClockDep) -> MobileHome:
    return service.home(session, user, clock.now_utc())


@router.post("/trips/{trip_id}/start", response_model=TripOut, summary="Start my trip",
             description="Requires Idempotency-Key. Documents are re-checked against today's "
                         "date in Dhaka; a refusal is recorded once as a blocked start.",
             responses={200: {"headers": _REPLAY_HEADER}}
             | error_responses(400, 401, 403, 404, 409, 422, examples=_ACTION_ERRORS))
def start_trip(trip_id: int, request: Request, body: RawBody, user: DriverUser,
               session: SessionDep, clock: ClockDep, key: IdempotencyKey = None) -> JSONResponse:
    now = clock.now_utc()
    return _respond(request, body, user, key, session, now, lambda: trips_service.start_trip(
        session, user.company_id, user.driver_id, trip_id, now))


@router.post("/trips/{trip_id}/complete", response_model=TripOut, summary="Complete my trip",
             description="Requires Idempotency-Key. Only a started trip can be completed.",
             responses={200: {"headers": _REPLAY_HEADER}}
             | error_responses(400, 401, 403, 404, 409, 422, examples=_ACTION_ERRORS))
def complete_trip(trip_id: int, request: Request, body: RawBody, user: DriverUser,
                  session: SessionDep, clock: ClockDep, key: IdempotencyKey = None) -> JSONResponse:
    now = clock.now_utc()
    return _respond(request, body, user, key, session, now, lambda: trips_service.complete_trip(
        session, user.company_id, user.driver_id, trip_id, now))
