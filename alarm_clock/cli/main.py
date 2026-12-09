"""CLI composition root: ``alarm-clock`` / ``python -m alarm_clock``."""

import sys
from collections.abc import Sequence

from alarm_clock.cli.cli_controller import EXIT_FAILURE, EXIT_OK, CliController
from alarm_clock.cli.cli_parser_builder import CliParserBuilder
from alarm_clock.cli.daemon_launcher import DaemonLauncher
from alarm_clock.cli.output_formatter import OutputFormatter
from alarm_clock.config.app_paths import AppPaths
from alarm_clock.constants import JOB_NAME
from alarm_clock.daemon.daemon_app import DaemonApp
from alarm_clock.domain.alarm_error import AlarmError
from alarm_clock.ipc.clock_not_found_error import ClockNotFoundError
from alarm_clock.ipc.daemon_client import DaemonClient
from alarm_clock.ipc.message_codec import MessageCodec
from alarm_clock.ipc.runtime_info_store import RuntimeInfoStore

DAEMON_COMMAND = "daemon"
COMMAND_METHOD_OVERRIDES = {"list": "list_alarms"}  # avoid shadowing the builtin name


def build_controller(app_paths: AppPaths) -> tuple[CliController, DaemonClient]:
    client = DaemonClient(RuntimeInfoStore(app_paths.runtime_file), MessageCodec())
    launcher = DaemonLauncher(app_paths, client)
    return CliController(client, launcher, OutputFormatter()), client


def run_daemon_in_foreground(app_paths: AppPaths, client: DaemonClient) -> int:
    if client.is_running():
        print("alarm is running")
        return EXIT_FAILURE
    return DaemonApp(app_paths).run()


def main(argv: Sequence[str] | None = None) -> int:
    args = CliParserBuilder().build().parse_args(argv)
    app_paths = AppPaths()
    controller, client = build_controller(app_paths)
    try:
        if args.command == DAEMON_COMMAND:
            return run_daemon_in_foreground(app_paths, client)
        method_name = COMMAND_METHOD_OVERRIDES.get(args.command, args.command)
        return getattr(controller, method_name)(args)
    except ClockNotFoundError:
        print(f"No Clock is found. Start it with: alarm-clock launch  ({JOB_NAME})", file=sys.stderr)
        return EXIT_FAILURE
    except AlarmError as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_FAILURE
    except KeyboardInterrupt:
        return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
