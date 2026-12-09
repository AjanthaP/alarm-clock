"""Decides which ringing alarms are due to be re-sent to listeners."""

import time
from collections.abc import Callable, Iterable

from alarm_clock.constants import RING_REPEAT_SECONDS
from alarm_clock.domain.alarm import Alarm

MonotonicClock = Callable[[], float]
# Ticks run about once a second and timers can fire a few ms early; allow for that.
TIMING_TOLERANCE_SECONDS = 0.25


class RingRepeater:
    """Remembers when each alarm was last sent, in memory only (not persisted).

    An alarm that is ringing but has no record (e.g. it was ringing before a daemon
    restart) is due for a repeat straight away.
    """

    def __init__(
        self,
        repeat_seconds: float = RING_REPEAT_SECONDS,
        monotonic_clock: MonotonicClock = time.monotonic,
    ) -> None:
        self._repeat_seconds = repeat_seconds
        self._monotonic_clock = monotonic_clock
        self._last_sent_at: dict[int, float] = {}

    def mark_sent(self, alarms: Iterable[Alarm]) -> None:
        sent_at = self._monotonic_clock()
        for alarm in alarms:
            self._last_sent_at[alarm.alarm_id] = sent_at

    def due_for_repeat(self, ringing_alarms: Iterable[Alarm]) -> list[Alarm]:
        """Return ringing alarms not sent within the repeat interval; forget the rest."""
        ringing_alarms = list(ringing_alarms)
        self._forget_all_except({alarm.alarm_id for alarm in ringing_alarms})
        current_time = self._monotonic_clock()
        threshold = self._repeat_seconds - TIMING_TOLERANCE_SECONDS
        return [
            alarm
            for alarm in ringing_alarms
            if current_time - self._last_sent_at.get(alarm.alarm_id, float("-inf")) >= threshold
        ]

    def _forget_all_except(self, ringing_alarm_ids: set[int]) -> None:
        """Drop alarms that were dismissed, snoozed, skipped or deleted."""
        for alarm_id in list(self._last_sent_at):
            if alarm_id not in ringing_alarm_ids:
                del self._last_sent_at[alarm_id]
