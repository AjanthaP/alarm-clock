"""Handles one client connection to the daemon."""

import logging
import socketserver

from alarm_clock.daemon.listener_channel import ListenerChannel

logger = logging.getLogger(__name__)

REGISTER_COMMAND = "register"


class ConnectionHandler(socketserver.StreamRequestHandler):
    """Answers request/response commands, or turns the connection into a listener on ``register``.

    ``self.server`` is an AlarmDaemonServer, which exposes the daemon's collaborators.
    """

    def handle(self) -> None:
        for raw_line in self.rfile:
            request = self._decode(raw_line)
            if request is None:
                continue
            if request.get("command") == REGISTER_COMMAND:
                self._serve_listener()
                return
            if not self._reply(self.server.command_dispatcher.dispatch(request)):
                return

    def _serve_listener(self) -> None:
        server = self.server
        channel = ListenerChannel(self.wfile, server.codec)
        if not channel.send({"ok": True, "data": {"registered": True}}):
            return
        server.listener_registry.register(channel)
        logger.info("Listener registered from %s", self.client_address)
        try:
            server.alarm_notifier.replay_ringing(channel, server.alarm_service.ringing_alarms())
            for _ in self.rfile:  # block until the CLI disconnects
                pass
        except OSError:
            pass
        finally:
            server.listener_registry.unregister(channel)
            logger.info("Listener from %s disconnected", self.client_address)

    def _decode(self, raw_line: bytes) -> dict | None:
        try:
            return self.server.codec.decode(raw_line)
        except ValueError as error:
            self._reply({"ok": False, "error": f"Malformed request: {error}"})
            return None

    def _reply(self, response: dict) -> bool:
        try:
            self.wfile.write(self.server.codec.encode(response))
            self.wfile.flush()
            return True
        except OSError:
            return False
