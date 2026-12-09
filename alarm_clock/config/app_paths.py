"""File-system locations used by the alarm clock."""

import os
from pathlib import Path

from alarm_clock.constants import HOME_ENV_VAR, JOB_NAME


class AppPaths:
    """Resolves the state, runtime and log file locations.

    The base directory is ``$ALARM_CLOCK_HOME`` when set, otherwise ``~/.alarm-clock-aj``.
    """

    def __init__(self, base_dir: Path | None = None) -> None:
        configured_dir = os.environ.get(HOME_ENV_VAR)
        default_dir = Path.home() / f".{JOB_NAME}"
        self.base_dir = Path(base_dir or configured_dir or default_dir)

    def ensure_base_dir(self) -> Path:
        self.base_dir.mkdir(parents=True, exist_ok=True)
        return self.base_dir

    @property
    def state_file(self) -> Path:
        return self.base_dir / "alarms.json"

    @property
    def runtime_file(self) -> Path:
        return self.base_dir / f"{JOB_NAME}.runtime.json"

    @property
    def log_file(self) -> Path:
        return self.base_dir / f"{JOB_NAME}.log"
