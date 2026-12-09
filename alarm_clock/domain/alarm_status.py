"""Lifecycle states of an alarm."""

from enum import Enum


class AlarmStatus(str, Enum):
    """SCHEDULED/SNOOZED alarms wait to ring, RINGING ones wait for the user,
    COMPLETED ones will never ring again.

    SKIPPED means the last ring reached no registered listener. A recurring alarm
    still waits for its next occurrence; a fixed one has none left, so it stays skipped.
    """

    SCHEDULED = "scheduled"
    RINGING = "ringing"
    SNOOZED = "snoozed"
    SKIPPED = "skipped"
    COMPLETED = "completed"

    @property
    def is_waiting_to_ring(self) -> bool:
        return self in (AlarmStatus.SCHEDULED, AlarmStatus.SNOOZED, AlarmStatus.SKIPPED)
