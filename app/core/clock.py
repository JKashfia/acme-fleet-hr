"""Source of the current time, so tests can fix "now"."""

from datetime import UTC, datetime
from typing import Annotated, Protocol

from fastapi import Depends


class Clock(Protocol):
    def now_utc(self) -> datetime:
        """Current time, timezone-aware, in UTC."""
        ...


class SystemClock:
    """The real clock used by the running application."""

    def now_utc(self) -> datetime:
        return datetime.now(UTC)


class FixedClock:
    """A clock that returns a set time; used in tests."""

    def __init__(self, moment: datetime) -> None:
        self.moment = moment.astimezone(UTC)

    def now_utc(self) -> datetime:
        return self.moment


_clock: Clock = SystemClock()


def get_clock() -> Clock:
    """FastAPI dependency returning the current clock (tests override it)."""
    return _clock


# Route parameter type for the clock.
ClockDep = Annotated[Clock, Depends(get_clock)]
