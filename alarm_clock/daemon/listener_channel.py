"""One registered CLI listener connection."""

import threading
from typing import BinaryIO

from alarm_clock.ipc.message_codec import MessageCodec


class ListenerChannel:
    """Serialises writes to one listener so concurrent pushes never interleave."""

    def __init__(self, output_stream: BinaryIO, codec: MessageCodec) -> None:
        self._output_stream = output_stream
        self._codec = codec
        self._write_lock = threading.Lock()

    def send(self, message: dict) -> bool:
        """Write a message; return False when the listener has gone away."""
        payload = self._codec.encode(message)
        with self._write_lock:
            try:
                self._output_stream.write(payload)
                self._output_stream.flush()
                return True
            except (OSError, ValueError):
                return False
