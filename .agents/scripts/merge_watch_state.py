from __future__ import annotations

import contextlib
import fcntl
import json
import os
import threading
from collections.abc import Callable, Generator, Sequence
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import harness_root_guard
import timestamps
from harness_shell import utc_now, utc_stamp
from merge_queue_watcher_post import MergedPull

REPORTED = "reported"
KEPT_NUMBERS = 500
WATCHER_PID = "watcher_pid"
ENDED_AT = "watcher_ended_at"
BLIND_SINCE = "watcher_blind_since"
OPEN = "open_pulls"
BLIND_GRACE = timedelta(minutes=3)
STATUS_MAX_AGE_SECONDS = 600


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


def _life_lock(state_path: Path) -> Path:
    return state_path.with_name(f".{state_path.name}.watcher.lock")


def is_watched(state_path: Path) -> bool:
    # why: a process number can belong to another program by now, but the lock goes with the watcher that held it
    try:
        with _life_lock(state_path).open("r") as lock:
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except FileNotFoundError:
        return False
    except BlockingIOError:
        return True
    return False


def record_watcher(state_path: Path, pid: int | None) -> None:
    _record(state_path, **{WATCHER_PID: pid, ENDED_AT: None, BLIND_SINCE: None})


def record_polling(state_path: Path) -> None:
    if not is_watched(state_path):
        record_watcher(state_path, None)


def _take_over(lock: int, state_path: Path, pid: int) -> None:
    fcntl.flock(lock, fcntl.LOCK_EX)
    os.truncate(lock, 0)
    os.write(lock, str(pid).encode())
    record_watcher(state_path, pid)


def record_present(state_path: Path) -> None:
    # why: a state file that was deleted or written anew no longer names the watcher that holds the lock
    if load_state(state_path).get(WATCHER_PID) is None and is_watched(state_path):
        record_watcher(state_path, int(_life_lock(state_path).read_text(encoding="utf-8") or 0) or None)


@contextlib.contextmanager
def sign_of_life(state_path: Path, pid: int, say: Callable[[str], None]) -> Generator[None]:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    lock = os.open(_life_lock(state_path), os.O_RDWR | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        say("another watcher runs already and keeps the sign of life until it ends; each merge is reported once")
        threading.Thread(target=_take_over, args=(lock, state_path, pid), daemon=True).start()
        # why: closing a lock that a thread waits for would block until it is free, so only the process end closes it
        yield
        return
    try:
        _take_over(lock, state_path, pid)
        yield
    finally:
        os.close(lock)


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


def push_problem(state_path: Path, state: dict[str, Any], now: datetime) -> tuple[str, str] | None:
    last_sign = str(state.get(ENDED_AT) or state.get("last_polled_at") or "")
    if state.get(ENDED_AT):
        return f"it ended at {last_sign}", last_sign
    if not is_watched(state_path):
        return f"its process {state.get(WATCHER_PID)} is gone, last polled {last_sign}", last_sign
    since = state.get(BLIND_SINCE)
    if since and now - datetime.fromisoformat(since) > BLIND_GRACE:
        return f"not every open pull request has had an attached listener since {since}", str(since)
    return None


def check_status(
    state_path: Path,
    *,
    max_age_seconds: int = STATUS_MAX_AGE_SECONDS,
    now_fn: Callable[[], datetime] = utc_now,
) -> tuple[int, str]:
    if not state_path.exists():
        return 1, f"MERGE WATCHER DOWN: state file missing ({state_path})"
    try:
        state = load_state(state_path)
    except RuntimeError as error:
        return 1, f"MERGE WATCHER DOWN: {error}"
    if state.get(WATCHER_PID) is not None:
        # why: a watcher that GitHub pushes to lives while its process and a listener do, however old its last look is
        if problem := push_problem(state_path, state, now_fn()):
            return 1, f"MERGE WATCHER DOWN: {problem[0]}"
        return 0, f"MERGE WATCHER OK: process {state[WATCHER_PID]} listens"
    raw_polled = state.get("last_polled_at")
    polled_dt = timestamps.parse_lenient(raw_polled) if raw_polled else None
    if polled_dt is None:
        return 1, "MERGE WATCHER DOWN: no poll timestamp recorded"
    age = (now_fn() - polled_dt).total_seconds()
    if age > max_age_seconds:
        return 1, f"MERGE WATCHER DOWN: last polled {raw_polled} ({int(age)}s ago, limit {max_age_seconds}s)"
    return 0, f"MERGE WATCHER OK: last polled {raw_polled} ({int(age)}s ago, limit {max_age_seconds}s)"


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
