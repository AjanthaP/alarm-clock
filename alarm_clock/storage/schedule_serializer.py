"""Converts Schedule objects to and from plain dictionaries."""

from alarm_clock.domain.daily_schedule import DailySchedule
from alarm_clock.domain.fixed_schedule import FixedSchedule
from alarm_clock.domain.schedule import Schedule
from alarm_clock.domain.weekly_schedule import WeeklySchedule

SCHEDULE_CLASSES = (FixedSchedule, DailySchedule, WeeklySchedule)


class ScheduleSerializer:
    """Registry-based (de)serialiser: add a class to SCHEDULE_CLASSES to support a new type."""

    def __init__(self) -> None:
        self._classes_by_type = {cls.type_name: cls for cls in SCHEDULE_CLASSES}

    def to_dict(self, schedule: Schedule) -> dict:
        return schedule.to_dict()

    def from_dict(self, data: dict) -> Schedule:
        schedule_class = self._classes_by_type.get(data.get("type", ""))
        if schedule_class is None:
            raise ValueError(f"Unknown schedule type in stored data: {data!r}")
        return schedule_class.from_dict(data)
