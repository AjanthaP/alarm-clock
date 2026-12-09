"""The Alarm entity and its state transitions."""

from dataclasses import dataclass
from datetime import datetime

from alarm_clock.domain.alarm_status import AlarmStatus
from alarm_clock.domain.schedule import Schedule


@dataclass
class Alarm:
    alarm_id: int
    message: str
    schedule: Schedule
    next_ring_at: datetime | None
    status: AlarmStatus = AlarmStatus.SCHEDULED

    @property
    def alarm_type(self) -> str:
        return self.schedule.type_name

    def is_due(self, now: datetime) -> bool:
        return (
            self.status.is_waiting_to_ring
            and self.next_ring_at is not None
            and self.next_ring_at <= now
        )

    def start_ringing(self) -> None:
        self.status = AlarmStatus.RINGING

    def snooze(self, until: datetime) -> None:
        self.next_ring_at = until
        self.status = AlarmStatus.SNOOZED

    def skip(self, now: datetime) -> None:
        """Nobody heard the ring: record it as skipped and move to the next occurrence."""
        self.next_ring_at = self.schedule.next_occurrence(now)
        self.status = AlarmStatus.SKIPPED

    def dismiss(self, now: datetime) -> None:
        """Stop ringing; recurring alarms move to their next occurrence."""
        self.next_ring_at = self.schedule.next_occurrence(now)
        self.status = AlarmStatus.SCHEDULED if self.next_ring_at else AlarmStatus.COMPLETED
