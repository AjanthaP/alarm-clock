"""Builds ring events and delivers them to registered listeners."""

import logging
from collections.abc import Iterable

from alarm_clock.constants import DATETIME_DISPLAY_FORMAT
from alarm_clock.daemon.listener_channel import ListenerChannel
from alarm_clock.daemon.listener_registry import ListenerRegistry
from alarm_clock.domain.alarm import Alarm

logger = logging.getLogger(__name__)

RING_EVENT = "ring"
SHUTDOWN_EVENT = "shutdown"


class AlarmNotifier:
    def __init__(self, listener_registry: ListenerRegistry) -> None:
        self._listener_registry = listener_registry

    def notify_ringing(self, alarms: Iterable[Alarm], is_repeat: bool = False) -> list[int]:
        """Broadcast each ring to every listener; return ids that reached no listener."""
        log_level = logging.DEBUG if is_repeat else logging.INFO  # repeats would flood the log
        unheard_alarm_ids = []
        for alarm in alarms:
            delivered_count = self._listener_registry.broadcast(self.build_ring_event(alarm))
            logger.log(
                log_level, "Alarm %s ringing; delivered to %d listener(s)", alarm.alarm_id, delivered_count
            )
            if delivered_count == 0:
                unheard_alarm_ids.append(alarm.alarm_id)
        return unheard_alarm_ids

    def replay_ringing(self, channel: ListenerChannel, alarms: Iterable[Alarm]) -> None:
        """Send already-ringing alarms to a listener that just registered."""
        for alarm in alarms:
            channel.send(self.build_ring_event(alarm))

    def notify_shutdown(self) -> None:
        self._listener_registry.broadcast({"event": SHUTDOWN_EVENT})

    @staticmethod
    def build_ring_event(alarm: Alarm) -> dict:
        ring_time = alarm.next_ring_at.strftime(DATETIME_DISPLAY_FORMAT) if alarm.next_ring_at else ""
        return {
            "event": RING_EVENT,
            "alarm_id": alarm.alarm_id,
            "message": alarm.message,
            "alarm_type": alarm.alarm_type,
            "ring_time": ring_time,
        }
