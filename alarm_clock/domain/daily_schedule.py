"""Alarm that recurs every day at the same time."""

from datetime import datetime, time, timedelta

from alarm_clock.constants import TIME_DISPLAY_FORMAT
from alarm_clock.domain.schedule import Schedule


class DailySchedule(Schedule):
    type_name = "recurring"

    def __init__(self, ring_time: time) -> None:
        self.ring_time = ring_time.replace(second=0, microsecond=0)

    def next_occurrence(self, after: datetime) -> datetime | None:
        candidate = datetime.combine(after.date(), self.ring_time)
        if candidate <= after:
            candidate += timedelta(days=1)
        return candidate

    def describe(self) -> str:
        return f"daily at {self.ring_time.strftime(TIME_DISPLAY_FORMAT)}"

    def to_dict(self) -> dict:
        return {"type": self.type_name, "time": self.ring_time.strftime(TIME_DISPLAY_FORMAT)}

    @classmethod
    def from_dict(cls, data: dict) -> "DailySchedule":
        return cls(time.fromisoformat(data["time"]))
