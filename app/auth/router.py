"""POST /api/v1/auth/login for fleet managers and HR officers."""

from fastapi import APIRouter

from app.auth import service
from app.auth.schemas import LoginRequest, LoginResponse
from app.core.clock import ClockDep
from app.core.database import SessionDep
from app.core.errors import error_responses

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])

_WRONG_LOGIN = {401: ("AUTH_INVALID_CREDENTIALS", {})}


@router.post(
    "/login",
    response_model=LoginResponse,
    summary="Staff login",
    description="Fleet managers and HR officers get a bearer token valid for 12 hours.",
    responses=error_responses(401, 422, examples=_WRONG_LOGIN),
)
def login(body: LoginRequest, session: SessionDep, clock: ClockDep) -> LoginResponse:
    return service.login_staff(session, body.username, body.password, clock.now_utc())
