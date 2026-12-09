"""Starts the daemon as a detached background process."""

import os
import subprocess
import sys
import time
from pathlib import Path

from alarm_clock.config.app_paths import AppPaths
from alarm_clock.constants import JOB_NAME
from alarm_clock.domain.alarm_error import AlarmError
from alarm_clock.ipc.daemon_client import DaemonClient

STARTUP_TIMEOUT_SECONDS = 10.0
STARTUP_POLL_SECONDS = 0.1
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class DaemonLauncher:
    def __init__(self, app_paths: AppPaths, daemon_client: DaemonClient) -> None:
        self._app_paths = app_paths
        self._daemon_client = daemon_client

    def launch(self) -> int:
        """Spawn ``python -m alarm_clock daemon`` detached; return the daemon's own pid.

        The pid comes from the daemon's ping reply, not ``Popen.pid``: on Windows a venv's
        python.exe is a launcher stub that starts the real interpreter as a child process.
        """
        self._app_paths.ensure_base_dir()
        command = [sys.executable, "-m", "alarm_clock", "daemon"]
        with open(self._app_paths.log_file, "ab") as log_stream:
            process = subprocess.Popen(
                command,
                cwd=PROJECT_ROOT,
                stdin=subprocess.DEVNULL,
                stdout=log_stream,
                stderr=log_stream,
                close_fds=True,
                **self._detach_options(),
            )
        daemon_details = self._wait_until_ready(process)
        return int(daemon_details["pid"])

    def _wait_until_ready(self, process: subprocess.Popen) -> dict:
        deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            daemon_details = self._daemon_client.ping()
            if daemon_details is not None:
                return daemon_details
            if process.poll() is not None:
                break
            time.sleep(STARTUP_POLL_SECONDS)
        raise AlarmError(
            f"{JOB_NAME} did not start; see the log at {self._app_paths.log_file}"
        )

    @staticmethod
    def _detach_options() -> dict:
        if os.name == "nt":
            flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
            return {"creationflags": flags}
        return {"start_new_session": True}
