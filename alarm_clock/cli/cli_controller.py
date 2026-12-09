"""One method per CLI command; each returns a process exit code."""

import argparse
import time
from collections.abc import Callable

from alarm_clock.cli.cli_parser_builder import ALL_TARGET
from alarm_clock.cli.daemon_launcher import DaemonLauncher
from alarm_clock.cli.output_formatter import OutputFormatter
from alarm_clock.constants import JOB_NAME
from alarm_clock.domain.alarm_error import AlarmError
from alarm_clock.ipc.daemon_client import DaemonClient

EXIT_OK = 0
EXIT_FAILURE = 1
STOP_WAIT_ATTEMPTS = 40
STOP_WAIT_SECONDS = 0.25

Output = Callable[[str], None]


def print_flushed(text: str) -> None:
    """Default output: flush so ring messages appear immediately even when piped."""
    print(text, flush=True)


class CliController:
    def __init__(
        self,
        daemon_client: DaemonClient,
        daemon_launcher: DaemonLauncher,
        formatter: OutputFormatter,
        output: Output = print_flushed,
    ) -> None:
        self._client = daemon_client
        self._launcher = daemon_launcher
        self._formatter = formatter
        self._output = output

    def launch(self, args: argparse.Namespace) -> int:
        if self._client.is_running():
            self._output("alarm is running")
            return EXIT_OK
        process_id = self._launcher.launch()
        self._output(f"{JOB_NAME} launched (pid {process_id})")
        return EXIT_OK

    def status(self, args: argparse.Namespace) -> int:
        details = self._client.ping()
        if details is None:
            self._output("No Clock is found")
            return EXIT_FAILURE
        self._output("running")
        self._output(
            f"  {JOB_NAME}: pid {details['pid']}, alarms {details['alarm_count']}, "
            f"ringing {details['ringing_count']}, listeners {details['listener_count']}"
        )
        return EXIT_OK

    def register(self, args: argparse.Namespace) -> int:
        try:
            self._client.listen(self._on_listener_event, on_registered=self._on_registered)
        except KeyboardInterrupt:
            self._output("Unregistered.")
            return EXIT_OK
        self._output(f"Disconnected: {JOB_NAME} is no longer running.")
        return EXIT_OK

    def add(self, args: argparse.Namespace) -> int:
        request_args = {"message": args.message, "type": args.alarm_type, "schedule": args.schedule}
        alarm = self._client.request("add", request_args)["alarm"]
        self._output(
            f"Alarm added. id: {alarm['alarm_id']}  ({alarm['schedule_text']}, "
            f"next ring {self._formatter.next_ring_text(alarm)})"
        )
        return EXIT_OK

    def list_alarms(self, args: argparse.Namespace) -> int:
        alarms = self._client.request("list")["alarms"]
        self._output(self._formatter.alarm_table(alarms))
        return EXIT_OK

    def delete(self, args: argparse.Namespace) -> int:
        alarm = self._client.request("delete", {"alarm_id": args.alarm_id})["alarm"]
        self._output(f"Alarm {alarm['alarm_id']} ({alarm['message']}) deleted.")
        return EXIT_OK

    def dismiss(self, args: argparse.Namespace) -> int:
        request_args = {"alarm_id": self._parse_target(args.target)}
        alarms = self._client.request("dismiss", request_args)["alarms"]
        self._output(f"Dismissed alarm(s): {self._formatter.alarm_ids(alarms)}")
        return EXIT_OK

    def snooze(self, args: argparse.Namespace) -> int:
        request_args = {"alarm_id": self._parse_target(args.target), "minutes": args.minutes}
        alarms = self._client.request("snooze", request_args)["alarms"]
        ring_again_at = self._formatter.next_ring_text(alarms[0])
        self._output(
            f"Snoozed alarm(s) {self._formatter.alarm_ids(alarms)} "
            f"for {args.minutes} min (until {ring_again_at})"
        )
        return EXIT_OK

    def stop(self, args: argparse.Namespace) -> int:
        if not self._client.is_running():
            self._output("No Clock is found")
            return EXIT_FAILURE
        self._client.request("stop")
        self._wait_until_stopped()
        self._output(f"{JOB_NAME} stopped.")
        return EXIT_OK

    def _wait_until_stopped(self) -> None:
        for _ in range(STOP_WAIT_ATTEMPTS):
            if not self._client.is_running():
                return
            time.sleep(STOP_WAIT_SECONDS)
        raise AlarmError(f"{JOB_NAME} did not stop in time")

    def _on_registered(self) -> None:
        self._output(f"Registered with {JOB_NAME}. Waiting for alarms... (Ctrl+C to stop)")

    def _on_listener_event(self, event: dict) -> None:
        event_type = event.get("event")
        if event_type == "ring":
            self._output(self._formatter.ring_line(event))
        elif event_type == "shutdown":
            self._output(f"{JOB_NAME} is shutting down.")

    @staticmethod
    def _parse_target(target: str) -> int | None:
        if target.lower() == ALL_TARGET:
            return None
        try:
            return int(target)
        except ValueError:
            raise AlarmError(f"Expected an alarm id or 'all', got '{target}'") from None
