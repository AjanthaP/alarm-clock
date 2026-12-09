"""Persists the daemon's RuntimeInfo so CLI processes can find it."""

import json
import os
from pathlib import Path

from alarm_clock.ipc.runtime_info import RuntimeInfo


class RuntimeInfoStore:
    def __init__(self, runtime_file: Path) -> None:
        self._runtime_file = runtime_file

    def write(self, runtime_info: RuntimeInfo) -> None:
        self._runtime_file.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = self._runtime_file.with_name(self._runtime_file.name + ".tmp")
        temporary_file.write_text(json.dumps(runtime_info.to_dict()), encoding="utf-8")
        os.replace(temporary_file, self._runtime_file)

    def read(self) -> RuntimeInfo | None:
        try:
            data = json.loads(self._runtime_file.read_text(encoding="utf-8"))
            return RuntimeInfo.from_dict(data)
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def clear(self, expected_pid: int | None = None) -> None:
        """Remove the file; with ``expected_pid`` only if it still belongs to that process."""
        current_info = self.read()
        if expected_pid is not None and current_info and current_info.pid != expected_pid:
            return
        try:
            self._runtime_file.unlink()
        except FileNotFoundError:
            pass
