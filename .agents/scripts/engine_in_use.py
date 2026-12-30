from __future__ import annotations

import itertools
import json
import re
import socket
import subprocess
from pathlib import Path
from typing import Any

import flow_recovery
import local_changes
from cleanup_guard import CleanupGuard

WRAPPER = "run_holon_flow.py"
LEASE_OWNER = re.compile(r"holon-flow pid=([1-9][0-9]*) runtime=\S+ host=(\S+)")
ANSWER_SECONDS = 30.0


def _output(command: list[str]) -> str | None:
    done = subprocess.run(
        command, capture_output=True, text=True, errors="replace", check=False, timeout=ANSWER_SECONDS
    )
    return done.stdout if done.returncode == 0 else None


def _is_flow(command: str) -> bool:
    words = command.split()
    # why: the program stands among the first words; a text that only mentions a flow comes later or in a longer word
    return any(Path(word).name == WRAPPER for word in words[:5]) or any(
        Path(word).name == "holon" and following == "flow" for word, following in itertools.pairwise(words[:6])
    )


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
    found = []
    for path in sorted((Path.home() / ".holon" / "flow-leases").glob("*.lease.json")):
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
    claims = [f"flow {claim}" for claim in CleanupGuard(root, root).live_flows()]
    return [*claims, *_leases(), *_processes(), *_containers()]
