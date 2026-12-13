from __future__ import annotations

import contextlib
import json
import re
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import flow_recovery
from slot_keeper_queue import STAMP_FORMAT, Entry, stamp

STALE_HEARTBEAT_SECONDS = 300.0
BEAN_FROM_INTENT = re.compile(r"intent-(\d{4})-")


def _parse_utc(raw: object) -> datetime | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        return datetime.strptime(raw.strip(), STAMP_FORMAT).replace(tzinfo=UTC)
    except ValueError:
        return None


def _rel_or_str(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def _resolve_worktree(root: Path, state: dict[str, Any], slug: str) -> Path | None:
    raw = state.get("worktree")
    if isinstance(raw, str) and raw.strip():
        wt = Path(raw)
        resolved = wt if wt.is_absolute() else root / wt
        if resolved.is_dir():
            return resolved
    return next((d for d in sorted(root.glob(f"apps/*/flow-{slug}")) if d.is_dir()), None)


def _resolve_intent(root: Path, state: dict[str, Any], slug: str) -> str | None:
    raw = state.get("intent_path")
    if isinstance(raw, str) and raw.strip():
        p = Path(raw)
        resolved = p if p.is_absolute() else root / p
        if resolved.is_file():
            return _rel_or_str(root, resolved)
    todo = root / "todo"
    if not todo.is_dir():
        return None
    for candidate in sorted(todo.glob("intent-*.json")):
        with contextlib.suppress(OSError, ValueError):
            data = json.loads(candidate.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("slug") == slug:
                return _rel_or_str(root, candidate)
    return None


def _checkpoint_ready_to_resume(worktree: Path, slug: str) -> Path | None:
    chk = flow_recovery.checkpoint_file(worktree, slug)
    if not chk.is_file():
        return None
    try:
        data = json.loads(chk.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    if data.get("current_stage") == "completed" or data.get("status") == "completed":
        return None
    return chk


def _lock_holder_alive(worktree: Path, slug: str, is_dead: Callable[[int], bool]) -> bool:
    holder = flow_recovery.lock_holder_for_slug(worktree, slug)
    if holder is None:
        return False
    holder_pid = holder.get("pid")
    return isinstance(holder_pid, int) and not isinstance(holder_pid, bool) and not is_dead(holder_pid)


def _stale_dead_pid(
    state: Any, now: datetime, stale_seconds: float, is_dead: Callable[[int], bool]
) -> int | None:
    if not isinstance(state, dict) or state.get("status") != "running" or state.get("exit_code") is not None:
        return None
    pid = state.get("pid")
    if not isinstance(pid, int) or isinstance(pid, bool) or not is_dead(pid):
        return None
    if state.get("wake_resume_pid") == pid:
        return None
    hb = _parse_utc(state.get("heartbeat_at") or state.get("start_time"))
    if hb is None or (now - hb).total_seconds() <= stale_seconds:
        return None
    return pid


def _entry_from_state_file(
    root: Path,
    path: Path,
    live_keys: set[str],
    now: datetime,
    stale_seconds: float,
    is_dead: Callable[[int], bool],
) -> tuple[Entry, int] | None:
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    pid = _stale_dead_pid(state, now, stale_seconds, is_dead)
    if pid is None:
        return None
    slug = str(state.get("slug") or path.name.removeprefix("flow_").removesuffix("_state.json"))
    worktree = _resolve_worktree(root, state, slug)
    if worktree is None or _lock_holder_alive(worktree, slug, is_dead):
        return None
    chk = _checkpoint_ready_to_resume(worktree, slug)
    intent_rel = _resolve_intent(root, state, slug)
    if chk is None or intent_rel is None:
        return None
    chk_rel = _rel_or_str(root, chk)
    if intent_rel in live_keys or chk_rel in live_keys:
        return None
    bean_match = BEAN_FROM_INTENT.search(Path(intent_rel).name)
    bean = bean_match.group(1) if bean_match else slug
    own_pr = state.get("pr_number") if isinstance(state.get("pr_number"), int) else None
    entry = Entry(
        bean=bean,
        intent_path=intent_rel,
        kind="resume",
        checkpoint=chk_rel,
        target_worktree=_rel_or_str(root, worktree),
        own_pr=own_pr,
    )
    return entry, pid


def stale_wake_resume_entries(
    root: Path,
    state_dir: Path,
    live_keys: set[str],
    now: datetime,
    stale_seconds: float = STALE_HEARTBEAT_SECONDS,
    is_dead: Callable[[int], bool] = flow_recovery.is_pid_dead,
) -> dict[str, tuple[Entry, int]]:
    if not state_dir.is_dir():
        return {}
    found: dict[str, tuple[Entry, int]] = {}
    for path in sorted(state_dir.glob("flow_*_state.json")):
        item = _entry_from_state_file(root, path, live_keys, now, stale_seconds, is_dead)
        if item is not None:
            found[item[0].intent_path] = item
    return found


def mark_wake_resumed(state_dir: Path, slug: str, dead_pid: int, now: datetime) -> None:
    path = state_dir / f"flow_{slug}_state.json"
    if not path.is_file():
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if not isinstance(data, dict):
        return
    data["wake_resume_pid"] = dead_pid
    data["wake_resumed_at"] = stamp(now)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
