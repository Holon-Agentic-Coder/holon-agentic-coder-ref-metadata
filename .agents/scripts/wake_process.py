from __future__ import annotations

import os
import subprocess
from collections.abc import Callable
from dataclasses import dataclass

Run = Callable[[list[str]], subprocess.CompletedProcess[str]]


def run_command(command: list[str]) -> subprocess.CompletedProcess[str]:
    # why: ps prints the start time in local time, which changes when the clock moves to another zone
    environment = {**os.environ, "TZ": "UTC", "LC_ALL": "C.UTF-8"} if command[0] == "ps" else None
    return subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=20, env=environment)


@dataclass(frozen=True)
class Process:
    started: str
    tty: str
    foreground: bool
