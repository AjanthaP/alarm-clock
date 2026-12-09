"""Converts Alarm entities to and from plain dictionaries."""

from datetime import datetime

from alarm_clock.domain.alarm import Alarm
from alarm_clock.domain.alarm_status import AlarmStatus
from alarm_clock.storage.schedule_serializer import ScheduleSerializer


class AlarmSerializer:
    def __init__(self, schedule_serializer: ScheduleSerializer) -> None:
        self._schedule_serializer = schedule_serializer

    def to_dict(self, alarm: Alarm) -> dict:
        return {
            "alarm_id": alarm.alarm_id,
            "message": alarm.message,
            "status": alarm.status.value,
            "next_ring_at": alarm.next_ring_at.isoformat() if alarm.next_ring_at else None,
            "schedule": self._schedule_serializer.to_dict(alarm.schedule),
        }

    def to_summary(self, alarm: Alarm) -> dict:
        """Stored fields plus display-only fields, used in daemon responses."""
        summary = self.to_dict(alarm)
        summary["alarm_type"] = alarm.alarm_type
        summary["schedule_text"] = alarm.schedule.describe()
        return summary

    def from_dict(self, data: dict) -> Alarm:
        next_ring_text = data.get("next_ring_at")
        return Alarm(
            alarm_id=int(data["alarm_id"]),
            message=str(data["message"]),
            schedule=self._schedule_serializer.from_dict(data["schedule"]),
            next_ring_at=datetime.fromisoformat(next_ring_text) if next_ring_text else None,
            status=AlarmStatus(data.get("status", AlarmStatus.SCHEDULED.value)),
        )
