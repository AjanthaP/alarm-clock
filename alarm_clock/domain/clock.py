"""Source of the current time, injectable so tests can control it."""

from datetime import datetime


class Clock:
    """Returns the current local wall-clock time (second precision)."""

    def now(self) -> datetime:
        return datetime.now().replace(microsecond=0)
