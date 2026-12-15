"""Login for staff and drivers (SRS-AUTH-01 to SRS-AUTH-03)."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.auth import repository
from app.auth.models import User
from app.auth.schemas import DriverLoginResponse, LoginResponse
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import TokenClaims, create_token, hash_password, verify_password

STAFF_ROLES = ("fleet_manager", "hr_officer")

# Checked when the username is unknown, so a wrong username takes as long as a wrong password.
_DUMMY_HASH = hash_password("not-a-real-password")


def _authenticate(session: Session, username: str, password: str, roles: tuple[str, ...]) -> User:
    """The user if the password matches and the role may use this login; otherwise 401.

    The error never says which part was wrong (SRS-AUTH-03).
    """
    user = repository.get_user_by_username(session, username)
    password_ok = verify_password(password, user.password_hash if user else _DUMMY_HASH)
    if user is None or not password_ok or user.role not in roles:
        raise AppError("AUTH_INVALID_CREDENTIALS", 401)
    return user


def _token_fields(user: User, now: datetime) -> dict[str, object]:
    minutes = get_settings().jwt_expires_minutes
    token = create_token(TokenClaims(user.id, user.role, user.company_id), now)
    return {
        "access_token": token,
        "expires_in": minutes * 60,
        "role": user.role,
        "company_id": user.company_id,
    }


def login_staff(session: Session, username: str, password: str, now: datetime) -> LoginResponse:
    user = _authenticate(session, username, password, STAFF_ROLES)
    return LoginResponse(**_token_fields(user, now))


def login_driver(session: Session, username: str, password: str,
                 now: datetime) -> DriverLoginResponse:
    user = _authenticate(session, username, password, ("driver",))
    driver = repository.get_driver_of_user(session, user)
    if driver is None:
        raise AppError("AUTH_INVALID_CREDENTIALS", 401)
    return DriverLoginResponse(
        **_token_fields(user, now), driver_id=driver.id, language=driver.language
    )
