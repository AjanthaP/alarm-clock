"""CLI-side connection to the alarm-clock-aj daemon."""

import socket
from collections.abc import Callable

from alarm_clock.constants import JOB_NAME, LOCAL_HOST
from alarm_clock.domain.alarm_error import AlarmError
from alarm_clock.ipc.clock_not_found_error import ClockNotFoundError
from alarm_clock.ipc.message_codec import MessageCodec
from alarm_clock.ipc.runtime_info_store import RuntimeInfoStore
from alarm_clock.ipc.socket_line_reader import SocketLineReader

CONNECT_TIMEOUT_SECONDS = 2.0
RESPONSE_TIMEOUT_SECONDS = 5.0
LISTEN_POLL_SECONDS = 0.5

EventHandler = Callable[[dict], None]


class DaemonClient:
    def __init__(self, runtime_store: RuntimeInfoStore, codec: MessageCodec) -> None:
        self._runtime_store = runtime_store
        self._codec = codec

    def ping(self) -> dict | None:
        """Return daemon details if a genuine alarm-clock-aj daemon answers, else None."""
        try:
            details = self.request("ping")
        except AlarmError:
            return None
        return details if details.get("name") == JOB_NAME else None

    def is_running(self) -> bool:
        return self.ping() is not None

    def request(self, command: str, args: dict | None = None) -> dict:
        """Send one command and return the response data; raise AlarmError on failure."""
        with self._connect() as connection:
            connection.settimeout(RESPONSE_TIMEOUT_SECONDS)
            response = self._exchange(connection, command, args or {})
        if not response.get("ok"):
            raise AlarmError(response.get("error") or "Unknown daemon error")
        return response.get("data") or {}

    def listen(self, on_event: EventHandler, on_registered: Callable[[], None] | None = None) -> None:
        """Register as a listener and forward pushed events until the daemon disconnects."""
        with self._connect() as connection:
            connection.settimeout(RESPONSE_TIMEOUT_SECONDS)
            reader = SocketLineReader(connection)
            connection.sendall(self._codec.encode({"command": "register"}))
            acknowledgement = self._read_message(reader)
            if not acknowledgement.get("ok"):
                raise AlarmError(acknowledgement.get("error") or "Registration failed")
            if on_registered is not None:
                on_registered()
            connection.settimeout(LISTEN_POLL_SECONDS)
            self._pump_events(reader, on_event)

    def _pump_events(self, reader: SocketLineReader, on_event: EventHandler) -> None:
        while True:
            try:
                line = reader.read_line()
            except socket.timeout:
                continue  # wake up regularly so Ctrl+C is handled promptly
            except OSError:
                return
            if line is None:
                return
            on_event(self._codec.decode(line))

    def _exchange(self, connection: socket.socket, command: str, args: dict) -> dict:
        try:
            connection.sendall(self._codec.encode({"command": command, "args": args}))
            return self._read_message(SocketLineReader(connection))
        except (OSError, ValueError) as error:
            raise AlarmError(f"Lost connection to {JOB_NAME}: {error}") from error

    def _read_message(self, reader: SocketLineReader) -> dict:
        line = reader.read_line()
        if line is None:
            raise AlarmError(f"{JOB_NAME} closed the connection")
        return self._codec.decode(line)

    def _connect(self) -> socket.socket:
        runtime_info = self._runtime_store.read()
        if runtime_info is None:
            raise ClockNotFoundError()
        try:
            address = (LOCAL_HOST, runtime_info.port)
            return socket.create_connection(address, timeout=CONNECT_TIMEOUT_SECONDS)
        except OSError:
            raise ClockNotFoundError() from None
