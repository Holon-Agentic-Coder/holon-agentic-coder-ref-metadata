from __future__ import annotations

import contextlib
import itertools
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
NO_FLOWS = (
    *("watch-slots", "watch-merges", "event-hub", "flow-watchdog"),
    *("launch-check", "intent-check", "admission-check", "doctor", "flow-runs", "flow-status"),
)
SLOT_RUN = "watch-slots"
SLOT_TABLE, SLOT_QUEUE, JOB_COMMAND = "--slot-table", "--queue", "--job-command"
SHORT_TABLE_CALLS = ("--once", "--status", "--close", "--open", "--release-card")
# why: the option parser of holon takes every beginning of a flag that fits no other flag of the command
SHORTEST_SPELLING = {
    **{SLOT_TABLE: "--sl", SLOT_QUEUE: "--q", JOB_COMMAND: "--job-c"},
    **{"--once": "--on", "--status": "--statu", "--close": "--cl", "--open": "--op", "--release-card": "--r"},
}
SHELLS = ("sh", "bash", "zsh", "fish", "dash")
LEASE_OWNER = re.compile(r"holon-flow pid=([1-9][0-9]{0,6}) runtime=\S+ host=(\S+)")
ANSWER_SECONDS = 30.0
UNREAD = "cannot be read"


def _output(command: list[str]) -> str | None:
    done = subprocess.run(
        command, capture_output=True, text=True, errors="replace", check=False, timeout=ANSWER_SECONDS
    )
    return done.stdout if done.returncode == 0 else None


def _spells(word: str, flag: str) -> bool:
    return word.startswith(SHORTEST_SPELLING[flag]) and flag.startswith(word)


def _is_lasting_slot_run(command: str) -> bool:
    words = [word.partition("=")[0] for word in command.split()]
    if not any(_spells(word, SLOT_TABLE) for word in words):
        # why: also a single pass over a queue starts its flows one after another and waits for each
        return any(_spells(word, SLOT_QUEUE) for word in words)
    # why: the process list drops the quotes, so what follows the job command can be a flag of that command
    own = itertools.takewhile(lambda word: not _spells(word, JOB_COMMAND), words)
    return not any(_spells(word, flag) for word in own for flag in SHORT_TABLE_CALLS)


def _is_flow(command: str, is_launch: bool) -> bool:
    # why: a shell can only mention a flow in its text, and the flow it starts has a row of its own
    if Path(command.split(None, 1)[0]).name.lstrip("-") in SHELLS:
        return False
    found = HOLON.search(command)
    is_wrapper = not is_launch and bool(WRAPPER.search(command))
    if found is not None and found[1] == SLOT_RUN:
        # why: a slot run starts flows for hours, so the engine must stay the same also while none of them lives
        return _is_lasting_slot_run(command)
    return is_wrapper or (found is not None and found[1] not in NO_FLOWS)


def _processes(is_launch: bool) -> list[str]:
    try:
        table = _output(["ps", "-axo", "pid=,command="])
    except (OSError, subprocess.SubprocessError):
        table = None
    if table is None:
        return [f"the processes {UNREAD}"]
    rows = [line.split(None, 1) for line in table.splitlines()]
    return [f"flow process {row[0]}" for row in rows if len(row) == 2 and _is_flow(row[1], is_launch)]


def _run_holders(root: Path) -> list[Path]:
    # why: after two hard deaths only the lock of the engine names the last run, so all three sources are read
    state_dir = Path(os.environ.get(flow_recovery.STATE_DIR_ENV) or root / ".subagent")
    apps = root / "apps"
    return [
        *(state_dir / "runs").glob("run-*.json"),
        *apps.glob("*/*/.holon/flow/run-*.json"),
        *apps.glob("*/.git/holon-flow-run-*.lock"),
        *apps.glob("*/*/.git/holon-flow-run-*.lock"),
    ]


def _runs(root: Path) -> tuple[set[str], set[str]]:
    living, elsewhere, ended = set[str](), set[str](), set[str]()
    for path in _run_holders(root):
        with contextlib.suppress(OSError, ValueError, OverflowError, KeyError, TypeError, AttributeError):
            holder: Any = json.loads(path.read_text(encoding="utf-8"))
            is_here = holder.get("host") in (None, socket.gethostname())
            found = elsewhere if not is_here else living if local_changes.is_alive(int(holder["pid"])) else ended
            found.add(str(holder["run_id"]))
    return living, ended - living - elsewhere


def _containers(runs: tuple[set[str], set[str]] | None) -> list[str]:
    try:
        label = f"label={flow_recovery.FLOW_RUN_LABEL}"
        shown = f'{{{{.Names}}}} {{{{.Label "{flow_recovery.FLOW_RUN_LABEL}"}}}}'
        table = _output(["docker", "ps", "--filter", label, "--format", shown])
    except FileNotFoundError:
        return []
    except (OSError, subprocess.SubprocessError):
        table = None
    if table is None:
        return [f"the containers {UNREAD}"]
    rows = [line.split() for line in table.splitlines() if line.strip()]
    if runs is None:
        return [f"container {row[0]}" for row in rows]
    living, ended = runs
    doubt = f" (whether its run lives {UNREAD})"
    return [f"container {row[0]}{'' if row[-1] in living else doubt}" for row in rows if row[-1] not in ended]


def _leases() -> list[str]:
    folder, found = Path.home() / ".holon" / "flow-leases", []
    try:
        names = sorted(name for name in os.listdir(folder) if name.endswith(".lease.json"))
    except FileNotFoundError:
        return []
    except OSError:
        return [f"the leases {UNREAD}"]
    for path in (folder / name for name in names):
        try:
            lease: Any = json.loads(path.read_text(encoding="utf-8"))
            owner = LEASE_OWNER.fullmatch(str(lease["owner"]))
        except FileNotFoundError:
            continue
        except (OSError, ValueError, KeyError, TypeError):
            owner = None
        if owner is None or owner[2] != socket.gethostname():
            found.append(f"lease {path.name} (its owner {UNREAD} on this host)")
        elif local_changes.is_alive(int(owner[1])):
            found.append(f"lease {path.name}")
    return found


def reasons(root: Path, *, is_launch: bool = False) -> list[str]:
    # why: the installed holon runs out of the main worktree of the target, so every live flow of any target uses it
    # why: a launch skips wrappers without a claim, itself among them, or parallel launches would refuse each other
    try:
        claims = [f"flow {claim}" for claim in CleanupGuard(root, root).live_flows()]
    except (OSError, ValueError, OverflowError) as failure:
        claims = [f"the flow registry {UNREAD}: {failure!r}"]
    # why: only a new launch ends the containers that a dead driver has left behind
    runs = _runs(root) if is_launch else None
    return [*claims, *_leases(), *_processes(is_launch), *_containers(runs)]
