"""Maps request commands to AlarmService use cases."""

import logging
import os
from collections.abc import Callable

from alarm_clock.constants import DEFAULT_SNOOZE_MINUTES, JOB_NAME
from alarm_clock.daemon.alarm_service import AlarmService
from alarm_clock.daemon.listener_registry import ListenerRegistry
from alarm_clock.domain.alarm import Alarm
from alarm_clock.domain.alarm_error import AlarmError
from alarm_clock.storage.alarm_serializer import AlarmSerializer

logger = logging.getLogger(__name__)

CommandHandler = Callable[[dict], dict]


class CommandDispatcher:
    """Request/response commands. ``register`` is streaming and lives in ConnectionHandler."""

    def __init__(
        self,
        alarm_service: AlarmService,
        alarm_serializer: AlarmSerializer,
        listener_registry: ListenerRegistry,
        stop_callback: Callable[[], None],
    ) -> None:
        self._alarm_service = alarm_service
        self._alarm_serializer = alarm_serializer
        self._listener_registry = listener_registry
        self._stop_callback = stop_callback
        self._handlers: dict[str, CommandHandler] = {
            "ping": self._handle_ping,
            "add": self._handle_add,
            "list": self._handle_list,
            "delete": self._handle_delete,
            "dismiss": self._handle_dismiss,
            "snooze": self._handle_snooze,
            "stop": self._handle_stop,
        }

    def dispatch(self, request: dict) -> dict:
        command = request.get("command")
        handler = self._handlers.get(command) if isinstance(command, str) else None
        if handler is None:
            return {"ok": False, "error": f"Unknown command: {command!r}"}
        try:
            return {"ok": True, "data": handler(request.get("args") or {})}
        except AlarmError as error:
            return {"ok": False, "error": str(error)}
        except (KeyError, TypeError, ValueError) as error:
            logger.warning("Invalid request %r: %s", request, error)
            return {"ok": False, "error": f"Invalid request: {error}"}

    def _handle_ping(self, args: dict) -> dict:
        alarms = self._alarm_service.list_alarms()
        return {
            "name": JOB_NAME,
            "pid": os.getpid(),
            "alarm_count": len(alarms),
            "ringing_count": len(self._alarm_service.ringing_alarms()),
            "listener_count": self._listener_registry.listener_count,
        }

    def _handle_add(self, args: dict) -> dict:
        schedule_tokens = [str(token) for token in args["schedule"]]
        alarm = self._alarm_service.add_alarm(str(args["message"]), str(args["type"]), schedule_tokens)
        return {"alarm": self._summarise(alarm)}

    def _handle_list(self, args: dict) -> dict:
        return {"alarms": [self._summarise(alarm) for alarm in self._alarm_service.list_alarms()]}

    def _handle_delete(self, args: dict) -> dict:
        alarm = self._alarm_service.delete_alarm(int(args["alarm_id"]))
        return {"alarm": self._summarise(alarm)}

    def _handle_dismiss(self, args: dict) -> dict:
        alarms = self._alarm_service.dismiss(self._optional_id(args))
        return {"alarms": [self._summarise(alarm) for alarm in alarms]}

    def _handle_snooze(self, args: dict) -> dict:
        minutes = int(args.get("minutes", DEFAULT_SNOOZE_MINUTES))
        alarms = self._alarm_service.snooze(self._optional_id(args), minutes)
        return {"alarms": [self._summarise(alarm) for alarm in alarms], "minutes": minutes}

    def _handle_stop(self, args: dict) -> dict:
        self._stop_callback()
        return {"stopping": True}

    @staticmethod
    def _optional_id(args: dict) -> int | None:
        alarm_id = args.get("alarm_id")
        return None if alarm_id is None else int(alarm_id)

    def _summarise(self, alarm: Alarm) -> dict:
        return self._alarm_serializer.to_summary(alarm)
