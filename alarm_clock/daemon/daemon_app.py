"""Composition root and main loop of the alarm-clock-aj daemon."""

import logging
import os
import sys
import threading
from datetime import datetime

from alarm_clock.config.app_paths import AppPaths
from alarm_clock.constants import JOB_NAME
from alarm_clock.daemon.alarm_daemon_server import AlarmDaemonServer
from alarm_clock.daemon.alarm_notifier import AlarmNotifier
from alarm_clock.daemon.alarm_scheduler import AlarmScheduler
from alarm_clock.daemon.alarm_service import AlarmService
from alarm_clock.daemon.command_dispatcher import CommandDispatcher
from alarm_clock.daemon.listener_registry import ListenerRegistry
from alarm_clock.daemon.ring_repeater import RingRepeater
from alarm_clock.domain.clock import Clock
from alarm_clock.domain.schedule_parser import ScheduleParser
from alarm_clock.ipc.message_codec import MessageCodec
from alarm_clock.ipc.runtime_info import RuntimeInfo
from alarm_clock.ipc.runtime_info_store import RuntimeInfoStore
from alarm_clock.storage.alarm_serializer import AlarmSerializer
from alarm_clock.storage.json_alarm_repository import JsonAlarmRepository
from alarm_clock.storage.schedule_serializer import ScheduleSerializer

logger = logging.getLogger(__name__)

STOP_POLL_SECONDS = 0.5


class DaemonApp:
    """Wires all daemon components together and runs until ``stop`` or Ctrl+C."""

    def __init__(self, app_paths: AppPaths) -> None:
        self._app_paths = app_paths
        self._stop_requested = threading.Event()
        self._runtime_store = RuntimeInfoStore(app_paths.runtime_file)

    def run(self) -> int:
        self._app_paths.ensure_base_dir()
        self._configure_logging()
        server, scheduler, notifier = self._build_components()
        server_thread = threading.Thread(target=server.serve_forever, name="alarm-server", daemon=True)
        server_thread.start()
        scheduler.start()
        self._publish_runtime_info(server.port)
        logger.info("%s started (pid %s, port %s)", JOB_NAME, os.getpid(), server.port)
        try:
            self._wait_for_stop()
        finally:
            self._shut_down(server, scheduler, notifier)
        return 0

    def request_stop(self) -> None:
        self._stop_requested.set()

    def _build_components(self) -> tuple[AlarmDaemonServer, AlarmScheduler, AlarmNotifier]:
        codec = MessageCodec()
        alarm_serializer = AlarmSerializer(ScheduleSerializer())
        repository = JsonAlarmRepository(self._app_paths.state_file, alarm_serializer)
        alarm_service = AlarmService(repository, ScheduleParser(), Clock())
        listener_registry = ListenerRegistry()
        alarm_notifier = AlarmNotifier(listener_registry)
        dispatcher = CommandDispatcher(
            alarm_service, alarm_serializer, listener_registry, stop_callback=self.request_stop
        )
        server = AlarmDaemonServer(dispatcher, alarm_service, alarm_notifier, listener_registry, codec)
        scheduler = AlarmScheduler(alarm_service, alarm_notifier, RingRepeater())
        return server, scheduler, alarm_notifier

    def _publish_runtime_info(self, port: int) -> None:
        started_at = datetime.now().replace(microsecond=0).isoformat()
        self._runtime_store.write(RuntimeInfo(JOB_NAME, os.getpid(), port, started_at))

    def _wait_for_stop(self) -> None:
        try:
            # Short waits (instead of one long wait) keep Ctrl+C responsive on Windows.
            while not self._stop_requested.wait(STOP_POLL_SECONDS):
                pass
        except KeyboardInterrupt:
            logger.info("Interrupted")

    def _shut_down(self, server: AlarmDaemonServer, scheduler: AlarmScheduler, notifier: AlarmNotifier) -> None:
        logger.info("%s stopping", JOB_NAME)
        self._runtime_store.clear(expected_pid=os.getpid())
        scheduler.stop()
        notifier.notify_shutdown()
        server.shutdown()
        server.server_close()
        logger.info("%s stopped", JOB_NAME)

    @staticmethod
    def _configure_logging() -> None:
        logging.basicConfig(
            stream=sys.stderr,
            level=logging.INFO,
            format="%(asctime)s %(levelname)s [%(threadName)s] %(name)s: %(message)s",
        )
