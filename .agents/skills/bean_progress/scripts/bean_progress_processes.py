from __future__ import annotations

import os
import re
import shlex
import subprocess
from dataclasses import dataclass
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
        return int(tok.split("=", 1)[1] if "=" in tok else tok)
    except ValueError:
        return previous


KNOWN_DOCKER_ROLES = ("intent-creator", "planner", "review-loop", "executor", "conflict-resolver")


def _role_from_name(name: str) -> str | None:
    for candidate in KNOWN_DOCKER_ROLES:
        if f"-{candidate}-" in name:
            return candidate
    return None


def _role_from_env_file(path_str: str) -> str | None:
    path = Path(path_str)
    if not path.is_file():
        return None
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    return next((line.split("=", 1)[1].strip() or None for line in lines if line.startswith("HOLON_ROLE=")), None)


def _flag_pair(tokens: list[str], idx: int) -> tuple[str, str | None]:
    tok = tokens[idx]
    if "=" in tok:
        flag, val = tok.split("=", 1)
        return flag, val
    return tok, (tokens[idx + 1] if idx + 1 < len(tokens) else None)


def _inline_role(tok: str, flag: str, val: str | None) -> str | None:
    if flag in {"-e", "--env"} and val is not None and val.startswith("HOLON_ROLE="):
        return val.split("=", 1)[1]
    if tok.startswith("-eHOLON_ROLE="):
        return tok.split("=", 1)[1]
    return None


@dataclass
class _DockerInfo:
    worktree: str | None = None
    role: str | None = None
    name_role: str | None = None
    env_file: str | None = None
    resolve: bool = False
    iteration: int | None = None


def _absorb_docker_token(info: _DockerInfo, tok: str, flag: str, val: str | None) -> None:
    if flag in {"-v", "--volume"} and val is not None:
        info.worktree = _sandbox_mount_worktree(val) or info.worktree
        return
    if (found_role := _inline_role(tok, flag, val)) is not None:
        info.role = found_role
        return
    if flag == "--name" and val is not None:
        info.name_role = _role_from_name(val) or info.name_role
        return
    if flag == "--env-file" and val is not None:
        info.env_file = val
        return
    if tok == "--resolve":
        info.resolve = True
        return
    if flag == "--iteration" and val is not None:
        info.iteration = _iteration_flag_value(val, info.iteration)


def _parse_docker_flow_info(tokens: list[str]) -> tuple[str | None, str | None, bool, int | None]:
    info = _DockerInfo()
    for idx, tok in enumerate(tokens):
        flag, val = _flag_pair(tokens, idx)
        _absorb_docker_token(info, tok, flag, val)

    env_role = _role_from_env_file(info.env_file) if info.env_file else None
    role = info.role or info.name_role or env_role
    if role is None and (info.resolve or info.iteration is not None):
        role = "review-loop"
    return info.worktree, role, info.resolve, info.iteration


def _is_flow_process(cmd: str) -> str | None:
    if "run_holon_flow.py" in cmd or re.search(r"(?:^|/|\s)holon\s+flow(?:\s|$)", cmd):
        return "flow"
    if "docker run" in cmd and (
        "HOLON_ROLE=" in cmd or "holon.flow.run=" in cmd or "holon/agent-" in cmd or "holon/orchestrator" in cmd
    ):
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
