from __future__ import annotations

import os
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import stoppages
from stoppages_flows import stamp

Run = Callable[[list[str]], subprocess.CompletedProcess[str]]
HEADLESS_FLAGS = frozenset({"-p", "--print"})
CONVERSATION_PROGRAMS: dict[str, str] = {
    "claude": "claude",
    "claude.exe": "claude",
    "agy": "antigravity",
    "antigravity": "antigravity",
    "pi": "pi",
}
AGENT_NAMES: dict[str, str] = {
    "claude": "Claude Code",
    "antigravity": "Antigravity",
    "pi": "pi",
}


def run_command(command: list[str]) -> subprocess.CompletedProcess[str]:
    # why: ps prints the start time in local time, which changes when the clock moves to another zone
    environment = {**os.environ, "TZ": "UTC", "LC_ALL": "C.UTF-8"} if command[0] == "ps" else None
    return subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=20, env=environment)


@dataclass(frozen=True)
class Process:
    started: str
    tty: str
    foreground: bool


def process_of(run: Run, pid: int) -> Process | None:
    done = run(["ps", "-p", str(pid), "-o", "lstart=,tty=,stat="])
    fields = done.stdout.split()
    if len(fields) < 7:
        if done.returncode == 0 or done.stderr.strip():
            raise RuntimeError(f"ps gave no usable answer for the conversation: exit {done.returncode}")
        return None
    status = fields[6]
    return None if status.startswith("Z") else Process(" ".join(fields[:5]), fields[5], "+" in status)


def is_same(one: Mapping[str, Any], other: Mapping[str, Any]) -> bool:
    return (one["pid"], one["started"]) == (other["pid"], other["started"])


def alert_text(conversation: Mapping[str, Any]) -> str:
    name = AGENT_NAMES.get(conversation.get("kind", "claude"), "Claude Code")
    return f"The main {name} conversation has ended, so nobody picks up stopped work. Please start it again."


def program_kind(words: Sequence[str]) -> str | None:
    if not words:
        return None
    name = Path(words[0]).name
    if kind := CONVERSATION_PROGRAMS.get(name):
        return kind
    if name == "node" and len(words) > 1 and Path(words[1]).name == "pi":
        return "pi"
    return None


def conversation_ancestor(run: Run, pid: int) -> tuple[int, list[str], str] | None:
    table = run(["ps", "-axo", "pid=,ppid=,command="]).stdout
    if stoppages.is_foreign_process(table, str(pid)):
        return None
    for found, command in stoppages.ancestors(table, str(pid)):
        words = command.split()
        if kind := program_kind(words):
            return int(found), words, kind
    return None


def find_own_conversation(
    run: Run, now: Callable[[], datetime], environment: Mapping[str, str], pid: int
) -> dict[str, Any] | None:
    found = conversation_ancestor(run, pid)
    if found is None:
        return None
    found_pid, words, kind = found
    if kind == "claude" and environment.get("CLAUDE_CODE_ENTRYPOINT", "cli") != "cli":
        return None
    if HEADLESS_FLAGS & set(words):
        return None
    proc = process_of(run, found_pid)
    if proc is None or proc.tty.startswith("?"):
        return None
    return {
        "pid": found_pid,
        "kind": kind,
        "started": proc.started,
        "pane": environment.get("TMUX_PANE", "") if environment.get("TMUX") else "",
        "socket": environment.get("TMUX", "").split(",")[0],
        "recorded_at": stamp(now()),
    }


def project_dir(environment: Mapping[str, str], payload: Mapping[str, Any], repo_root: Path | None) -> Path | None:
    if explicit := environment.get("CLAUDE_PROJECT_DIR"):
        return Path(explicit)
    workspaces = payload.get("workspacePaths")
    if isinstance(workspaces, list) and workspaces and isinstance(workspaces[0], str) and workspaces[0]:
        return Path(workspaces[0])
    if isinstance(cwd := payload.get("cwd"), str) and cwd:
        return Path(cwd)
    return repo_root
