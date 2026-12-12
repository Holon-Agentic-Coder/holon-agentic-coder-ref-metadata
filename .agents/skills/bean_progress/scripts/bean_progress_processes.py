from __future__ import annotations

import os
import re
import shlex
import subprocess
from pathlib import Path

from bean_progress_models import ProcessInfo


def scan_processes(*, no_ps: bool = False) -> list[ProcessInfo]:
    if no_ps:
        return []
    try:
        proc = subprocess.run(
            ["ps", "-eo", "pid=,ppid=,etime=,stat=,command="],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if proc.returncode != 0:
        return []

    items: list[ProcessInfo] = []
    for line in proc.stdout.splitlines():
        m = re.match(r"^\s*(\d+)\s+(\d+)\s+(\S+)\s+(\S+)\s+(.*)$", line)
        if not m:
            continue
        items.append(
            ProcessInfo(
                pid=int(m.group(1)),
                ppid=int(m.group(2)),
                etime=m.group(3),
                stat=m.group(4),
                command=m.group(5),
            )
        )
    return items


def detect_session_owner(pid: int, by_pid: dict[int, ProcessInfo]) -> str:
    current = by_pid.get(pid)
    visited: set[int] = set()
    hops = 0
    while current and hops < 12:
        ppid = current.ppid
        if ppid <= 1 or ppid in visited:
            break
        visited.add(ppid)
        ancestor = by_pid.get(ppid)
        if ancestor is None:
            break
        cmd_lower = ancestor.command.lower()
        first_token = Path(cmd_lower.split()[0]).name if cmd_lower.split() else ""
        if "antigravity" in cmd_lower or first_token == "agy":
            return "Antigravity"
        if first_token == "claude" or "/claude" in cmd_lower:
            return "Claude Code"
        if first_token == "codex" or "/codex" in cmd_lower:
            return "Codex"
        current = ancestor
        hops += 1
    return "terminal"


def _extract_flag_value(tokens: list[str], flag: str) -> str | None:
    for idx, tok in enumerate(tokens):
        if tok == flag and idx + 1 < len(tokens):
            return tokens[idx + 1]
        if tok.startswith(f"{flag}="):
            return tok.split("=", 1)[1]
    return None


SANDBOX_WORKSPACE_MOUNT = ":/home/holon/.holon-sandbox/workspace"


def _sandbox_mount_worktree(mount: str) -> str | None:
    if SANDBOX_WORKSPACE_MOUNT not in mount:
        return None
    return os.path.realpath(mount.split(":", 1)[0])


def _iteration_flag_value(tok: str, previous: int | None) -> int | None:
    try:
        return int(tok.split("=", 1)[1])
    except ValueError:
        return previous


def _parse_docker_flow_info(tokens: list[str]) -> tuple[str | None, str | None, bool, int | None]:
    worktree: str | None = None
    role: str | None = None
    resolve = False
    iteration: int | None = None

    for idx, tok in enumerate(tokens):
        nxt = tokens[idx + 1] if idx + 1 < len(tokens) else None
        if tok in {"-v", "--volume"} and nxt is not None:
            worktree = _sandbox_mount_worktree(nxt) or worktree
        if tok == "-e" and nxt is not None and nxt.startswith("HOLON_ROLE="):
            role = nxt.split("=", 1)[1]
        if tok == "--resolve":
            resolve = True
        if tok.startswith("--iteration="):
            iteration = _iteration_flag_value(tok, iteration)
    return worktree, role, resolve, iteration


def _is_flow_process(cmd: str) -> str | None:
    if "run_holon_flow.py" in cmd or re.search(r"(?:^|/|\s)holon\s+flow(?:\s|$)", cmd):
        return "flow"
    if "docker run" in cmd and ("HOLON_ROLE=" in cmd or "holon/agent-" in cmd):
        return "docker"
    if ("sleep " in cmd or "wait_for.py" in cmd) and ("flow-" in cmd or "holon-agentic-coder/pull" in cmd):
        return "waiter"
    return None


SHELL_MARKERS = ("/bin/sh", "zsh", "bash")


def _shell_flow_grandparent(ppid: int, by_pid: dict[int, ProcessInfo], flow_pids: set[int]) -> int | None:
    parent = by_pid.get(ppid)
    if parent is None or ppid <= 1 or not any(marker in parent.command for marker in SHELL_MARKERS):
        return None
    return parent.ppid if parent.ppid in flow_pids else None


def _flow_parent_pid(pid: int, by_pid: dict[int, ProcessInfo], flow_pids: set[int]) -> int | None:
    ppid = by_pid[pid].ppid
    if ppid in flow_pids:
        return ppid
    return _shell_flow_grandparent(ppid, by_pid, flow_pids)


def _find_root_pid(pid: int, by_pid: dict[int, ProcessInfo], flow_pids: set[int]) -> int:
    cur = pid
    seen: set[int] = set()
    while cur in by_pid and cur not in seen:
        seen.add(cur)
        parent = _flow_parent_pid(cur, by_pid, flow_pids)
        if parent is None:
            break
        cur = parent
    return cur


def _command_tokens(command: str) -> list[str]:
    try:
        return shlex.split(command)
    except ValueError:
        return command.split()
