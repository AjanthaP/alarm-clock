"""Reads newline-terminated messages from a socket."""

import socket

CHUNK_SIZE_BYTES = 4096


class SocketLineReader:
    """Buffers socket data and yields one line at a time.

    Unlike ``socket.makefile``, a ``socket.timeout`` raised while waiting keeps the
    buffer intact, so callers can poll with a short timeout (keeps Ctrl+C responsive
    on Windows) and simply retry.
    """

    def __init__(self, connection: socket.socket) -> None:
        self._connection = connection
        self._buffer = b""

    def read_line(self) -> bytes | None:
        """Return the next line without its newline, or ``None`` at end of stream."""
        while b"\n" not in self._buffer:
            chunk = self._connection.recv(CHUNK_SIZE_BYTES)
            if not chunk:
                return None
            self._buffer += chunk
        line, _, self._buffer = self._buffer.partition(b"\n")
        return line
