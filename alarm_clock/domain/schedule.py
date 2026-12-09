"""Abstract schedule contract shared by every alarm type."""

from abc import ABC, abstractmethod
from datetime import datetime


class Schedule(ABC):
    """Decides when an alarm rings.

    Contract: ``next_occurrence(after)`` returns a datetime strictly later than
    ``after``, or ``None`` when the schedule will never fire again.
    """

    type_name: str = ""

    @abstractmethod
    def next_occurrence(self, after: datetime) -> datetime | None:
        """Return the first ring time strictly after ``after``."""

    @abstractmethod
    def describe(self) -> str:
        """Human readable summary, e.g. ``daily at 07:00``."""

    @abstractmethod
    def to_dict(self) -> dict:
        """JSON-serialisable representation (must include ``type``)."""
