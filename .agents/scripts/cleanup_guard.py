from __future__ import annotations

import os
import socket
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import flow_registry
from harness_shell import git, utc_stamp

DEFERRED_EXIT = 3
STATE_DIR_ENV = "HOLON_FLOW_STATE_DIR"
APPS_DIRECTORY = "apps"
BASELINE_DIRECTORY = Path("todo") / "flow-baseline"
BACKUP_DIRECTORY = Path("todo") / "stale-worktree-backups"
PENDING_NOTE = BASELINE_DIRECTORY / "cleanup-pending.md"


class CleanupDeferred(RuntimeError):
    pass


def repository_directory(repo: Path | str) -> Path:
    path = Path(repo).resolve()
    if path.name == ".git":
        return path.parent
    done = git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")
    common = Path(done.stdout.strip()).resolve() if done.returncode == 0 else path
    return common.parent if common.name == ".git" else common


def _registry_entries(state_dir: Path) -> list[Path]:
    try:
        names = os.listdir(flow_registry.registry_dir(state_dir))
    except FileNotFoundError:
        return []
    return [flow_registry.registry_dir(state_dir) / name for name in sorted(names) if name.endswith(".json")]


def _is_readable(claim: Mapping[str, Any] | None) -> bool:
    pid = claim.get("pid") if claim else None
    return isinstance(pid, int) and not isinstance(pid, bool) and pid > 1


@dataclass(frozen=True)
class CleanupGuard:
    harness_root: Path
    repo: Path

    @property
    def workspace(self) -> Path:
        directory = repository_directory(self.repo)
        # why: a run from a harness worktree has its own empty .subagent; the flows register beside the real apps/
        return directory.parent.parent if directory.parent.name == APPS_DIRECTORY else self.harness_root.resolve()

    @property
    def baseline_dir(self) -> Path:
        return self.workspace / BASELINE_DIRECTORY

    def _state_dirs(self) -> list[Path]:
        roots = [self.workspace / ".subagent", self.harness_root.resolve() / ".subagent"]
        override = os.environ.get(STATE_DIR_ENV)
        return list(dict.fromkeys([*roots, *([Path(override).resolve()] if override else [])]))

    def _uses_another_repository(self, claim: Mapping[str, Any]) -> bool:
        directory = repository_directory(self.repo)
        worktree = claim.get("worktree")
        if directory.parent.name != APPS_DIRECTORY or not isinstance(worktree, str) or not worktree:
            return False
        place = Path(worktree).resolve()
        return place.is_relative_to(directory.parent) and not place.is_relative_to(directory)

    def _blocking_flow(self, entry: Path) -> str | None:
        claim = flow_registry._read_claim(entry)
        if claim is None and not entry.exists():
            return None
        if claim is None or not _is_readable(claim):
            return f"{entry.stem} (entry cannot be read)"
        if not flow_registry._claim_is_live(claim) or self._uses_another_repository(claim):
            return None
        # why: a process of another host name cannot be looked up here, so nobody would ever see it end
        doubt = "" if claim.get("host") in (None, "", socket.gethostname()) else " of another host, cannot be read here"
        return f"{entry.stem} (pid {claim['pid']}{doubt})"

    def live_flows(self) -> list[str]:
        flows: list[str] = []
        for state_dir in self._state_dirs():
            try:
                entries = _registry_entries(state_dir)
            except OSError as error:
                flows.append(f"registry {state_dir} cannot be read: {error}")
                continue
            flows += [flow for entry in entries if (flow := self._blocking_flow(entry)) is not None]
        return list(dict.fromkeys(flows))

    def require_no_live_flow(self) -> None:
        flows = self.live_flows()
        if flows:
            raise CleanupDeferred(", ".join(flows))

    def defer(self, command: str, reason: CleanupDeferred) -> int:
        note = self.workspace / PENDING_NOTE
        noted = f"noted in {note}"
        try:
            note.parent.mkdir(parents=True, exist_ok=True)
            with note.open("a", encoding="utf-8") as handle:
                handle.write(f"\n- {utc_stamp()}: `{command}` postponed, live flows: {reason}\n")
        except OSError as error:
            noted = f"not noted: {error}"
        print(f"CLEANUP DEFERRED: live flows: {reason}; run `{command}` when none is live ({noted})")
        return DEFERRED_EXIT
