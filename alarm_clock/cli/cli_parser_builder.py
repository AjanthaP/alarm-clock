"""argparse definition of the ``alarm-clock`` command line."""

import argparse

from alarm_clock.constants import DEFAULT_SNOOZE_MINUTES, JOB_NAME

ALL_TARGET = "all"
ADD_EXAMPLES = """examples:
  alarm-clock add "goto doctor" fixed "2026-Dec-25 09:30"
  alarm-clock add "wake-up" recurring daily 07:00
  alarm-clock add "gym" custom Mon,Tue,Wed 18:00
"""


class CliParserBuilder:
    """Builds the top-level parser; one small method per sub-command group."""

    def build(self) -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(
            prog="alarm-clock",
            description=f"CLI alarm clock backed by the '{JOB_NAME}' background job.",
        )
        subparsers = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
        self._add_lifecycle_commands(subparsers)
        self._add_alarm_commands(subparsers)
        self._add_ringing_commands(subparsers)
        return parser

    @staticmethod
    def _add_lifecycle_commands(subparsers: argparse._SubParsersAction) -> None:
        subparsers.add_parser("launch", help=f"start the '{JOB_NAME}' background job")
        subparsers.add_parser("status", help="show whether the clock is running")
        subparsers.add_parser("register", help="receive alarm rings in this terminal")
        subparsers.add_parser("stop", help="stop the background job")
        subparsers.add_parser("daemon", help="run the clock in the foreground (debugging)")

    @staticmethod
    def _add_alarm_commands(subparsers: argparse._SubParsersAction) -> None:
        add_parser = subparsers.add_parser(
            "add",
            help="add an alarm and print its id",
            epilog=ADD_EXAMPLES,
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )
        add_parser.add_argument("message", help="text shown when the alarm rings")
        add_parser.add_argument("alarm_type", choices=["fixed", "recurring", "custom"])
        add_parser.add_argument(
            "schedule", nargs="+", help='"YYYY-MMM-DD HH:MM" | daily HH:MM | Mon,Tue HH:MM'
        )
        subparsers.add_parser("list", help="list all alarms")
        delete_parser = subparsers.add_parser("delete", help="delete an alarm")
        delete_parser.add_argument("alarm_id", type=int)

    @staticmethod
    def _add_ringing_commands(subparsers: argparse._SubParsersAction) -> None:
        dismiss_parser = subparsers.add_parser("dismiss", help="dismiss ringing alarm(s)")
        dismiss_parser.add_argument(
            "target", nargs="?", default=ALL_TARGET, help="alarm id or 'all' (default)"
        )
        snooze_parser = subparsers.add_parser("snooze", help="snooze ringing alarm(s)")
        snooze_parser.add_argument(
            "target", nargs="?", default=ALL_TARGET, help="alarm id or 'all' (default)"
        )
        snooze_parser.add_argument(
            "-m", "--minutes", type=int, default=DEFAULT_SNOOZE_MINUTES,
            help=f"minutes to postpone (default {DEFAULT_SNOOZE_MINUTES})",
        )
