"""Threaded TCP server that carries the daemon's collaborators to each handler."""

import socketserver

from alarm_clock.constants import LOCAL_HOST
from alarm_clock.daemon.alarm_notifier import AlarmNotifier
from alarm_clock.daemon.alarm_service import AlarmService
from alarm_clock.daemon.command_dispatcher import CommandDispatcher
from alarm_clock.daemon.connection_handler import ConnectionHandler
from alarm_clock.daemon.listener_registry import ListenerRegistry
from alarm_clock.ipc.message_codec import MessageCodec


class AlarmDaemonServer(socketserver.ThreadingTCPServer):
    """Binds to localhost only; port 0 lets the OS choose a free port."""

    daemon_threads = True
    allow_reuse_address = False

    def __init__(
        self,
        command_dispatcher: CommandDispatcher,
        alarm_service: AlarmService,
        alarm_notifier: AlarmNotifier,
        listener_registry: ListenerRegistry,
        codec: MessageCodec,
        port: int = 0,
    ) -> None:
        self.command_dispatcher = command_dispatcher
        self.alarm_service = alarm_service
        self.alarm_notifier = alarm_notifier
        self.listener_registry = listener_registry
        self.codec = codec
        super().__init__((LOCAL_HOST, port), ConnectionHandler)

    @property
    def port(self) -> int:
        return self.server_address[1]
