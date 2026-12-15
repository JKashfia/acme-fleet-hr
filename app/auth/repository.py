"""Database access for users. Usernames are unique across companies."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import User
from app.fleet.models import Driver


def get_user_by_username(session: Session, username: str) -> User | None:
    return session.scalar(select(User).where(User.username == username))


def get_user(session: Session, user_id: int) -> User | None:
    return session.get(User, user_id)


def get_driver_of_user(session: Session, user: User) -> Driver | None:
    """The driver record linked to a driver user, in the same company."""
    if user.driver_id is None:
        return None
    return session.scalar(
        select(Driver).where(Driver.id == user.driver_id, Driver.company_id == user.company_id)
    )
