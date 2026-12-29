from __future__ import annotations

import contextlib
import fcntl
import json
import os
from collections.abc import Generator, Sequence
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import harness_root_guard
from harness_shell import utc_stamp
from merge_queue_watcher_post import MergedPull

REPORTED = "reported"
KEPT_NUMBERS = 500
WATCHER_PID = "watcher_pid"
ENDED_AT = "watcher_ended_at"
BLIND_SINCE = "watcher_blind_since"
OPEN = "open_pulls"
BLIND_GRACE = timedelta(minutes=3)


def load_state(state_path: Path) -> dict[str, Any]:
    if not state_path.exists():
        return {"last_polled_at": None, "repos": {}}
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"unreadable watcher state {state_path}: {error}") from error
    if not isinstance(data, dict):
        raise RuntimeError(f"invalid watcher state {state_path}: expected JSON object")
    data.setdefault("repos", {})
    return data


def save_state(state_path: Path, state: dict[str, Any]) -> None:
    refusal = harness_root_guard.real_workspace_refusal("merge_queue_watcher", "--state", state_path)
    if refusal:
        raise RuntimeError(refusal)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = state_path.with_name(f".{state_path.name}.tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(state_path)


@contextlib.contextmanager
def locked(state_path: Path) -> Generator[None]:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    with state_path.with_name(f".{state_path.name}.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def _record(state_path: Path, **facts: object) -> None:
    with locked(state_path):
        state = load_state(state_path)
        if any(state.get(key) != value for key, value in facts.items()):
            save_state(state_path, {**state, **facts})


def living_watcher(state: dict[str, Any]) -> int | None:
    pid = state.get(WATCHER_PID)
    return pid if isinstance(pid, int) and not state.get(ENDED_AT) and dead_watcher(state) is None else None


def record_watcher(state_path: Path, pid: int | None) -> int | None:
    # why: a single look or a second watcher must not take over the sign of life of the one that runs
    other = living_watcher(load_state(state_path))
    if other is None or other == pid:
        _record(state_path, **{WATCHER_PID: pid, ENDED_AT: None, BLIND_SINCE: None})
        return None
    return other


def record_end(state_path: Path, pid: int) -> None:
    if load_state(state_path).get(WATCHER_PID) == pid:
        _record(state_path, **{ENDED_AT: utc_stamp()})


def open_before(state_path: Path, repo: str) -> list[int]:
    return list((load_state(state_path)["repos"].get(repo) or {}).get(OPEN) or [])


def record_open(state_path: Path, repo: str, numbers: Sequence[int]) -> None:
    if open_before(state_path, repo) == list(numbers):
        return
    with locked(state_path):
        state = load_state(state_path)
        state["repos"].setdefault(repo, {})[OPEN] = list(numbers)
        save_state(state_path, state)


def record_blind(state_path: Path, blind: bool) -> None:
    since = load_state(state_path).get(BLIND_SINCE)
    if blind != bool(since):
        _record(state_path, **{BLIND_SINCE: utc_stamp() if blind else None})


def push_problem(state: dict[str, Any], now: datetime) -> tuple[str, str] | None:
    last_sign = str(state.get(ENDED_AT) or state.get("last_polled_at") or "")
    if state.get(ENDED_AT):
        return f"it ended at {last_sign}", last_sign
    if dead := dead_watcher(state):
        return f"its process {dead} is gone, last polled {last_sign}", last_sign
    since = state.get(BLIND_SINCE)
    if since and now - datetime.fromisoformat(since) > BLIND_GRACE:
        return f"not every open pull request has had an attached listener since {since}", str(since)
    return None


def dead_watcher(state: dict[str, Any]) -> int | None:
    pid = state.get(WATCHER_PID)
    if not isinstance(pid, int):
        return None
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return pid
    except PermissionError:
        return None
    return None


def is_reported(repo_state: dict[str, Any], number: int) -> bool:
    return str(number) in (repo_state.get(REPORTED) or {})


def remember_reported(repo_state: dict[str, Any], pr: MergedPull) -> None:
    known = {**(repo_state.get(REPORTED) or {}), str(pr.number): pr.merged_at}
    repo_state[REPORTED] = dict(sorted(known.items(), key=lambda entry: entry[1])[-KEPT_NUMBERS:])


def advance_cursor(repo_state: dict[str, Any], merges: Sequence[MergedPull]) -> None:
    if not merges:
        return
    newest_at = merges[-1].merged_at
    newest_prs = [pr.number for pr in merges if pr.merged_at == newest_at]
    if repo_state.get("last_seen_merged_at") == newest_at:
        prior = repo_state.get("last_seen_prs") or []
        newest_prs = sorted({*(int(x) for x in prior if isinstance(x, int)), *newest_prs})
    repo_state["last_seen_merged_at"] = newest_at
    repo_state["last_seen_prs"] = newest_prs
