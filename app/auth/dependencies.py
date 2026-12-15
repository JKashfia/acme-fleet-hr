"""Who is calling, and may they use this route (SRS-AUTH-03, D-09).

Every protected route depends on require_role(...): no token or a bad token
gives 401 AUTH_REQUIRED; a valid token with another role gives 403 FORBIDDEN.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth import repository
from app.core.clock import ClockDep
from app.core.database import SessionDep
from app.core.errors import AppError
from app.core.security import TokenError, decode_token

_bearer = HTTPBearer(auto_error=False, description="Token from a login endpoint")


@dataclass(frozen=True)
class CurrentUser:
    user_id: int
    role: str
    company_id: int
    driver_id: int | None = None
    language: str = "en"


def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    session: SessionDep,
    clock: ClockDep,
) -> CurrentUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError("AUTH_REQUIRED", 401)
    try:
        claims = decode_token(credentials.credentials, clock.now_utc())
    except TokenError:
        raise AppError("AUTH_REQUIRED", 401) from None
    user = repository.get_user(session, claims.user_id)
    if user is None or user.role != claims.role or user.company_id != claims.company_id:
        raise AppError("AUTH_REQUIRED", 401)

    current = CurrentUser(user.id, user.role, user.company_id, user.driver_id)
    if user.role == "driver":
        driver = repository.get_driver_of_user(session, user)
        if driver is None:
            raise AppError("AUTH_REQUIRED", 401)
        current = CurrentUser(user.id, user.role, user.company_id, driver.id, driver.language)
        # Mobile error messages use the driver's language (SRS-MOB-04).
        request.state.language = driver.language
    # Only ids are kept for the request log; never names or tokens (SRS-LOG-01).
    request.state.user_id = current.user_id
    request.state.company_id = current.company_id
    return current


def require_role(*roles: str) -> Callable[..., CurrentUser]:
    """Dependency that lets only the given roles through (403 FORBIDDEN otherwise)."""

    def _check(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
        if user.role not in roles:
            raise AppError("FORBIDDEN", 403)
        return user

    return _check


fleet_manager_only = require_role("fleet_manager")
hr_officer_only = require_role("hr_officer")
staff_only = require_role("fleet_manager", "hr_officer")
driver_only = require_role("driver")
