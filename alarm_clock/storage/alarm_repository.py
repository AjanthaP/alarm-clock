"""Persistence port for alarms (Dependency Inversion boundary)."""

from abc import ABC, abstractmethod

from alarm_clock.domain.alarm import Alarm


class AlarmRepository(ABC):
    @abstractmethod
    def next_id(self) -> int:
        """Reserve and return a new, never reused alarm id."""

    @abstractmethod
    def save(self, alarm: Alarm) -> None:
        """Insert or update an alarm."""

    @abstractmethod
    def find(self, alarm_id: int) -> Alarm | None:
        """Return the alarm or ``None``."""

    @abstractmethod
    def remove(self, alarm_id: int) -> bool:
        """Delete an alarm; return whether it existed."""

    @abstractmethod
    def find_all(self) -> list[Alarm]:
        """All alarms ordered by id."""
