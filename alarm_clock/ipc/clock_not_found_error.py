"""Raised when no running alarm-clock-aj daemon can be reached."""

from alarm_clock.domain.alarm_error import AlarmError


class ClockNotFoundError(AlarmError):
    def __init__(self) -> None:
        super().__init__("No Clock is found")
