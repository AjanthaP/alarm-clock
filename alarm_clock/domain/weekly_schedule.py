"""Alarm that recurs on selected weekdays (the ``custom`` alarm type)."""

from collections.abc import Iterable
from datetime import datetime, time, timedelta

from alarm_clock.constants import TIME_DISPLAY_FORMAT, WEEKDAY_NAMES
from alarm_clock.domain.schedule import Schedule

DAYS_TO_SCAN = 8  # today + a full week guarantees a match


class WeeklySchedule(Schedule):
    type_name = "custom"

    def __init__(self, weekdays: Iterable[int], ring_time: time) -> None:
        self.weekdays = tuple(sorted(set(weekdays)))
        if not self.weekdays:
            raise ValueError("A custom schedule needs at least one weekday")
        self.ring_time = ring_time.replace(second=0, microsecond=0)

    def next_occurrence(self, after: datetime) -> datetime | None:
        for day_offset in range(DAYS_TO_SCAN):
            candidate_date = after.date() + timedelta(days=day_offset)
            candidate = datetime.combine(candidate_date, self.ring_time)
            if candidate.weekday() in self.weekdays and candidate > after:
                return candidate
        return None

    def describe(self) -> str:
        return f"{','.join(self.weekday_names)} at {self.ring_time.strftime(TIME_DISPLAY_FORMAT)}"

    @property
    def weekday_names(self) -> list[str]:
        return [WEEKDAY_NAMES[weekday] for weekday in self.weekdays]

    def to_dict(self) -> dict:
        return {
            "type": self.type_name,
            "days": self.weekday_names,
            "time": self.ring_time.strftime(TIME_DISPLAY_FORMAT),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "WeeklySchedule":
        weekdays = [WEEKDAY_NAMES.index(day_name) for day_name in data["days"]]
        return cls(weekdays, time.fromisoformat(data["time"]))
