"""Alarm repository backed by a single JSON file."""

import json
import logging
import os
from pathlib import Path

from alarm_clock.domain.alarm import Alarm
from alarm_clock.storage.alarm_repository import AlarmRepository
from alarm_clock.storage.alarm_serializer import AlarmSerializer

logger = logging.getLogger(__name__)


class JsonAlarmRepository(AlarmRepository):
    """Keeps alarms in memory and rewrites the JSON file atomically on every change.

    Not thread-safe on its own; callers (AlarmService) serialise access.
    """

    def __init__(self, state_file: Path, serializer: AlarmSerializer) -> None:
        self._state_file = state_file
        self._serializer = serializer
        self._alarms_by_id: dict[int, Alarm] = {}
        self._last_id = 0
        self._load()

    def next_id(self) -> int:
        self._last_id += 1
        return self._last_id

    def save(self, alarm: Alarm) -> None:
        self._alarms_by_id[alarm.alarm_id] = alarm
        self._persist()

    def find(self, alarm_id: int) -> Alarm | None:
        return self._alarms_by_id.get(alarm_id)

    def remove(self, alarm_id: int) -> bool:
        if self._alarms_by_id.pop(alarm_id, None) is None:
            return False
        self._persist()
        return True

    def find_all(self) -> list[Alarm]:
        return [self._alarms_by_id[alarm_id] for alarm_id in sorted(self._alarms_by_id)]

    def _load(self) -> None:
        if not self._state_file.exists():
            return
        try:
            state = json.loads(self._state_file.read_text(encoding="utf-8"))
            alarms = [self._serializer.from_dict(item) for item in state.get("alarms", [])]
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            self._quarantine_corrupt_file(error)
            return
        self._alarms_by_id = {alarm.alarm_id: alarm for alarm in alarms}
        highest_stored_id = max(self._alarms_by_id, default=0)
        self._last_id = max(int(state.get("last_id", 0)), highest_stored_id)

    def _quarantine_corrupt_file(self, error: Exception) -> None:
        backup_file = self._state_file.with_name(self._state_file.name + ".corrupt")
        os.replace(self._state_file, backup_file)
        logger.error("State file was corrupt (%s); moved to %s", error, backup_file)

    def _persist(self) -> None:
        state = {
            "last_id": self._last_id,
            "alarms": [self._serializer.to_dict(alarm) for alarm in self.find_all()],
        }
        self._state_file.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = self._state_file.with_name(self._state_file.name + ".tmp")
        temporary_file.write_text(json.dumps(state, indent=2), encoding="utf-8")
        os.replace(temporary_file, self._state_file)
