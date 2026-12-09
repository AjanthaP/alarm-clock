"""Alarm use cases executed inside the daemon."""

import threading
from collections.abc import Sequence
from datetime import timedelta

from alarm_clock.domain.alarm import Alarm
from alarm_clock.domain.alarm_error import AlarmError
from alarm_clock.domain.alarm_status import AlarmStatus
from alarm_clock.domain.clock import Clock
from alarm_clock.domain.schedule_parser import ScheduleParser
from alarm_clock.storage.alarm_repository import AlarmRepository


class AlarmService:
    """Thread-safe façade over the repository; every public method holds one lock."""

    def __init__(
        self, repository: AlarmRepository, schedule_parser: ScheduleParser, clock: Clock
    ) -> None:
        self._repository = repository
        self._schedule_parser = schedule_parser
        self._clock = clock
        self._lock = threading.RLock()

    def add_alarm(self, message: str, alarm_type: str, schedule_tokens: Sequence[str]) -> Alarm:
        clean_message = message.strip()
        if not clean_message:
            raise AlarmError("Alarm message cannot be empty")
        with self._lock:
            now = self._clock.now()
            schedule = self._schedule_parser.parse(alarm_type, schedule_tokens, now)
            alarm = Alarm(
                alarm_id=self._repository.next_id(),
                message=clean_message,
                schedule=schedule,
                next_ring_at=schedule.next_occurrence(now),
            )
            self._repository.save(alarm)
            return alarm

    def list_alarms(self) -> list[Alarm]:
        with self._lock:
            return self._repository.find_all()

    def delete_alarm(self, alarm_id: int) -> Alarm:
        with self._lock:
            alarm = self._get_existing(alarm_id)
            self._repository.remove(alarm_id)
            return alarm

    def ringing_alarms(self) -> list[Alarm]:
        with self._lock:
            return [a for a in self._repository.find_all() if a.status is AlarmStatus.RINGING]

    def ring_due_alarms(self) -> list[Alarm]:
        """Move every due alarm to RINGING and return the ones that just started."""
        with self._lock:
            now = self._clock.now()
            due_alarms = [alarm for alarm in self._repository.find_all() if alarm.is_due(now)]
            for alarm in due_alarms:
                alarm.start_ringing()
                self._repository.save(alarm)
            return due_alarms

    def skip_unheard(self, alarm_ids: Sequence[int]) -> list[Alarm]:
        """Mark alarms whose ring reached no listener as SKIPPED (only if still ringing)."""
        with self._lock:
            now = self._clock.now()
            skipped_alarms = []
            for alarm_id in alarm_ids:
                alarm = self._repository.find(alarm_id)
                if alarm is not None and alarm.status is AlarmStatus.RINGING:
                    alarm.skip(now)
                    self._repository.save(alarm)
                    skipped_alarms.append(alarm)
            return skipped_alarms

    def dismiss(self, alarm_id: int | None) -> list[Alarm]:
        """Dismiss one ringing alarm, or all of them when ``alarm_id`` is None."""
        with self._lock:
            now = self._clock.now()
            target_alarms = self._ringing_targets(alarm_id)
            for alarm in target_alarms:
                alarm.dismiss(now)
                self._repository.save(alarm)
            return target_alarms

    def snooze(self, alarm_id: int | None, minutes: int) -> list[Alarm]:
        """Postpone one ringing alarm (or all) by ``minutes``."""
        if minutes < 1:
            raise AlarmError("Snooze minutes must be at least 1")
        with self._lock:
            snooze_until = self._clock.now() + timedelta(minutes=minutes)
            target_alarms = self._ringing_targets(alarm_id)
            for alarm in target_alarms:
                alarm.snooze(snooze_until)
                self._repository.save(alarm)
            return target_alarms

    def _ringing_targets(self, alarm_id: int | None) -> list[Alarm]:
        if alarm_id is None:
            ringing = self.ringing_alarms()
            if not ringing:
                raise AlarmError("No alarm is ringing right now")
            return ringing
        alarm = self._get_existing(alarm_id)
        if alarm.status is not AlarmStatus.RINGING:
            raise AlarmError(f"Alarm {alarm_id} is not ringing (status: {alarm.status.value})")
        return [alarm]

    def _get_existing(self, alarm_id: int) -> Alarm:
        alarm = self._repository.find(alarm_id)
        if alarm is None:
            raise AlarmError(f"Alarm {alarm_id} not found")
        return alarm
