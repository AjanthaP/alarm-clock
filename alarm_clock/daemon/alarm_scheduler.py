"""Background thread that rings alarms when they become due."""

import logging
import threading

from alarm_clock.constants import SCHEDULER_TICK_SECONDS
from alarm_clock.daemon.alarm_notifier import AlarmNotifier
from alarm_clock.daemon.alarm_service import AlarmService
from alarm_clock.daemon.ring_repeater import RingRepeater

logger = logging.getLogger(__name__)


class AlarmScheduler:
    def __init__(
        self,
        alarm_service: AlarmService,
        alarm_notifier: AlarmNotifier,
        ring_repeater: RingRepeater,
        tick_seconds: float = SCHEDULER_TICK_SECONDS,
    ) -> None:
        self._alarm_service = alarm_service
        self._alarm_notifier = alarm_notifier
        self._ring_repeater = ring_repeater
        self._tick_seconds = tick_seconds
        self._stop_requested = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="alarm-scheduler", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_requested.set()
        if self._thread is not None:
            self._thread.join(timeout=self._tick_seconds * 2)

    def tick(self) -> None:
        """Ring newly due alarms and repeat ringing ones (public so tests can drive it)."""
        try:
            self._ring_newly_due_alarms()
            self._repeat_ringing_alarms()
        except Exception:  # keep the scheduler alive no matter what
            logger.exception("Scheduler tick failed")

    def _ring_newly_due_alarms(self) -> None:
        newly_ringing = self._alarm_service.ring_due_alarms()
        if not newly_ringing:
            return
        unheard_alarm_ids = self._alarm_notifier.notify_ringing(newly_ringing)
        self._ring_repeater.mark_sent(newly_ringing)
        if unheard_alarm_ids:
            skipped_alarms = self._alarm_service.skip_unheard(unheard_alarm_ids)
            for alarm in skipped_alarms:
                logger.warning("Alarm %s skipped: no listener registered", alarm.alarm_id)

    def _repeat_ringing_alarms(self) -> None:
        """Re-send alarms still ringing (not yet dismissed/snoozed) every repeat interval.

        Unlike the first ring, a repeat that reaches nobody does not skip the alarm:
        it keeps ringing so a listener that registers again still gets it.
        """
        repeat_alarms = self._ring_repeater.due_for_repeat(self._alarm_service.ringing_alarms())
        if repeat_alarms:
            self._alarm_notifier.notify_ringing(repeat_alarms, is_repeat=True)
            self._ring_repeater.mark_sent(repeat_alarms)

    def _run(self) -> None:
        self.tick()
        while not self._stop_requested.wait(self._tick_seconds):
            self.tick()
