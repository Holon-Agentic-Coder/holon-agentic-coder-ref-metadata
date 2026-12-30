from __future__ import annotations

import json
import os
import re
import socket
import subprocess
from pathlib import Path
from typing import Any

import flow_recovery
import local_changes
from cleanup_guard import CleanupGuard

PYTHON = r"(?:^|[/\s])python[\d.]*\s+(?:-[XW]\s+\S+\s+|-\w+\s+)*"
PROGRAM = rf"(?:^|{PYTHON}|(?:^|/)uv\s+run\s+)(?:\S*/)?"
WRAPPER = re.compile(rf"{PROGRAM}run_holon_flow\.py(?:\s|$)", re.IGNORECASE)
HOLON = re.compile(
    rf"(?:{PROGRAM}holon|{PYTHON}-m\s+sandbox_executor(?:\.cli)?)"
    r"(?:\s+--flow-log-dir(?:=|\s+)\S+|\s+-\S+)*\s+([a-z][a-z-]*)",
    re.IGNORECASE,
)
WATCHERS = ("watch-slots", "watch-merges", "event-hub", "flow-watchdog")
SHELLS = ("sh", "bash", "zsh", "fish", "dash")
LEASE_OWNER = re.compile(r"holon-flow pid=([1-9][0-9]{0,6}) runtime=\S+ host=(\S+)")
ANSWER_SECONDS = 30.0


def _output(command: list[str]) -> str | None:
    done = subprocess.run(
        command, capture_output=True, text=True, errors="replace", check=False, timeout=ANSWER_SECONDS
    )
    return done.stdout if done.returncode == 0 else None


def _is_flow(command: str) -> bool:
    # why: a shell can only mention a flow in its text, and the flow it starts has a row of its own
    if Path(command.split(None, 1)[0]).name.lstrip("-") in SHELLS:
        return False
    found = HOLON.search(command)
    return bool(WRAPPER.search(command)) or (found is not None and found[1] not in WATCHERS)


def _processes() -> list[str]:
    try:
        table = _output(["ps", "-axo", "pid=,command="])
    except (OSError, subprocess.SubprocessError):
        table = None
    if table is None:
        return ["the processes cannot be read"]
    rows = [line.split(None, 1) for line in table.splitlines()]
    return [f"flow process {row[0]}" for row in rows if len(row) == 2 and _is_flow(row[1])]


def _containers() -> list[str]:
    try:
        label = f"label={flow_recovery.FLOW_RUN_LABEL}"
        names = _output(["docker", "ps", "--filter", label, "--format", "{{.Names}}"])
    except FileNotFoundError:
        return []
    except (OSError, subprocess.SubprocessError):
        names = None
    return ["the containers cannot be read"] if names is None else [f"container {name}" for name in names.split()]


def _leases() -> list[str]:
    folder, found = Path.home() / ".holon" / "flow-leases", []
    try:
        names = sorted(name for name in os.listdir(folder) if name.endswith(".lease.json"))
    except FileNotFoundError:
        return []
    except OSError:
        return ["the leases cannot be read"]
    for path in (folder / name for name in names):
        try:
            lease: Any = json.loads(path.read_text(encoding="utf-8"))
            owner = LEASE_OWNER.fullmatch(str(lease["owner"]))
        except FileNotFoundError:
            continue
        except (OSError, ValueError, KeyError, TypeError):
            owner = None
        if owner is None or owner[2] != socket.gethostname() or local_changes.is_alive(int(owner[1])):
            found.append(f"lease {path.name}")
    return found


def reasons(root: Path) -> list[str]:
    # why: the installed holon runs out of the main worktree of the target, so every live flow of any target uses it
    try:
        claims = [f"flow {claim}" for claim in CleanupGuard(root, root).live_flows()]
    except (OSError, ValueError, OverflowError) as failure:
        claims = [f"the flow registry cannot be read: {failure!r}"]
    return [*claims, *_leases(), *_processes(), *_containers()]
