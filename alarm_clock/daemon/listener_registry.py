"""Keeps track of CLIs registered to receive ring messages."""

import threading

from alarm_clock.daemon.listener_channel import ListenerChannel


class ListenerRegistry:
    def __init__(self) -> None:
        self._channels: list[ListenerChannel] = []
        self._lock = threading.Lock()

    def register(self, channel: ListenerChannel) -> None:
        with self._lock:
            self._channels.append(channel)

    def unregister(self, channel: ListenerChannel) -> None:
        with self._lock:
            if channel in self._channels:
                self._channels.remove(channel)

    @property
    def listener_count(self) -> int:
        with self._lock:
            return len(self._channels)

    def broadcast(self, message: dict) -> int:
        """Send to every listener, dropping dead ones; return how many received it."""
        with self._lock:
            channels_snapshot = list(self._channels)
        delivered_count = 0
        for channel in channels_snapshot:
            if channel.send(message):
                delivered_count += 1
            else:
                self.unregister(channel)
        return delivered_count
