from __future__ import annotations

import contextlib
import json
import re
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import flow_recovery
from slot_keeper_queue import STAMP_FORMAT, Entry, OpenPrFiles, OpenPrHeads, stamp

STALE_HEARTBEAT_SECONDS = 300.0
OUTAGE_COOLDOWN_SECONDS = 300.0
BEAN_FROM_INTENT = re.compile(r"intent-(\d{4})-")
FLOW_BRANCH_SLUG = re.compile(r"(?:^|/)I-\d+-([^/]+?)(?:/|$)")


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


def _numbers_from_mapping(source: Mapping[Any, Any]) -> set[int]:
    numbers: set[int] = set()
    for key, value in source.items():
        if isinstance(key, int) and not isinstance(key, bool):
            numbers.add(key)
        elif isinstance(key, tuple) and len(key) == 2 and isinstance(key[1], int):
            numbers.add(key[1])
        elif isinstance(key, str) and isinstance(value, Mapping):
            numbers.update(num for num in value if isinstance(num, int) and not isinstance(num, bool))
    return numbers


def _open_pr_numbers(pr_heads: OpenPrHeads | None, pr_files: OpenPrFiles | None) -> set[int]:
    numbers: set[int] = set()
    if pr_heads:
        numbers.update(_numbers_from_mapping(pr_heads))
    if pr_files:
        numbers.update(_numbers_from_mapping(pr_files))
    return numbers


def _flow_slug_from_ref(ref: str) -> str:
    match = FLOW_BRANCH_SLUG.search(ref)
    if match:
        return match.group(1)
    return Path(ref.strip()).name.removeprefix("flow-")


def _pr_heads_have_slug(pr_heads: OpenPrHeads | None, slug: str) -> bool:
    for key, value in (pr_heads or {}).items():
        if isinstance(key, tuple) and len(key) == 2 and isinstance(value, str) and _flow_slug_from_ref(value) == slug:
            return True
        if (
            isinstance(key, str)
            and isinstance(value, Mapping)
            and any(_flow_slug_from_ref(str(head)) == slug for head in value.values())
        ):
            return True
    return False


def _blocker_flow_active(
    root: Path,
    ref: str,
    live_keys: set[str],
    pr_heads: OpenPrHeads | None,
    is_dead: Callable[[int], bool],
) -> bool:
    slug = _flow_slug_from_ref(ref)
    if not slug:
        return False
    if any(slug in key for key in live_keys):
        return True
    if any(wt.is_dir() and _lock_holder_alive(wt, slug, is_dead) for wt in sorted(root.glob(f"apps/*/flow-{slug}"))):
        return True
    return _pr_heads_have_slug(pr_heads, slug)


def _outage_park_ready(state: Mapping[str, Any], now: datetime, cooldown: float) -> bool:
    parked_at = _parse_utc(state.get("parked_at") or state.get("heartbeat_at") or state.get("start_time"))
    return parked_at is not None and (now - parked_at).total_seconds() >= cooldown


def _quota_park_ready(state: Mapping[str, Any], now: datetime) -> bool:
    resume_after = _parse_utc(state.get("resume_after"))
    return resume_after is None or now >= resume_after


def _overlap_park_ready(
    root: Path,
    state: Mapping[str, Any],
    live_keys: set[str],
    is_dead: Callable[[int], bool],
    pr_heads: OpenPrHeads | None,
    pr_files: OpenPrFiles | None,
) -> bool:
    open_prs = _open_pr_numbers(pr_heads, pr_files)
    if any(isinstance(num, int) and num in open_prs for num in (state.get("blocking_prs") or [])):
        return False
    return not any(
        isinstance(ref, str) and _blocker_flow_active(root, ref, live_keys, pr_heads, is_dead)
        for ref in (state.get("blocking_flows") or [])
    )


def _parked_ready_pid(
    root: Path,
    state: Any,
    live_keys: set[str],
    now: datetime,
    is_dead: Callable[[int], bool],
    pr_heads: OpenPrHeads | None,
    pr_files: OpenPrFiles | None,
    outage_cooldown_seconds: float,
) -> int | None:
    if not isinstance(state, dict) or state.get("wake_resumed_at") is not None:
        return None
    status = state.get("status")
    if status not in {"parked", "parked_outage", "parked_quota"}:
        return None
    raw_pid = state.get("pid")
    pid = raw_pid if isinstance(raw_pid, int) and not isinstance(raw_pid, bool) else 0
    if pid and state.get("wake_resume_pid") == pid:
        return None
    if status == "parked_outage":
        return pid if _outage_park_ready(state, now, outage_cooldown_seconds) else None
    if status == "parked_quota":
        return pid if _quota_park_ready(state, now) else None
    return pid if _overlap_park_ready(root, state, live_keys, is_dead, pr_heads, pr_files) else None


def _stale_dead_pid(state: Any, now: datetime, stale_seconds: float, is_dead: Callable[[int], bool]) -> int | None:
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


def _read_json_dict(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    with contextlib.suppress(OSError, ValueError):
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    return None


def _fallback_heartbeat_at(root: Path, state_dir: Path, state: Mapping[str, Any], slug: str) -> object:
    candidates: list[Path] = [state_dir / "flows" / f"{slug}.json"]
    worktree = _resolve_worktree(root, dict(state), slug)
    if worktree is not None:
        candidates.append(flow_recovery.run_record_path(worktree, slug, state_dir=state_dir))
        candidates.append(flow_recovery.legacy_run_record_path(worktree, slug))
    for candidate in candidates:
        entry = _read_json_dict(candidate)
        if entry and entry.get("heartbeat_at"):
            return entry["heartbeat_at"]
    return None


def _resolve_entry_state(root: Path, path: Path) -> tuple[dict[str, Any], str] | None:
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(state, dict):
        return None
    slug = str(state.get("slug") or path.name.removeprefix("flow_").removesuffix("_state.json"))
    if not state.get("heartbeat_at") and (fallback_hb := _fallback_heartbeat_at(root, path.parent, state, slug)):
        updated: dict[str, Any] = {**state, "heartbeat_at": fallback_hb}
        return updated, slug
    return state, slug


def _entry_from_state_file(
    root: Path,
    path: Path,
    live_keys: set[str],
    now: datetime,
    stale_seconds: float,
    is_dead: Callable[[int], bool],
    pr_heads: OpenPrHeads | None = None,
    pr_files: OpenPrFiles | None = None,
    outage_cooldown_seconds: float = OUTAGE_COOLDOWN_SECONDS,
) -> tuple[Entry, int] | None:
    resolved = _resolve_entry_state(root, path)
    if resolved is None:
        return None
    state, slug = resolved
    pid = _stale_dead_pid(state, now, stale_seconds, is_dead)
    if pid is None:
        pid = _parked_ready_pid(root, state, live_keys, now, is_dead, pr_heads, pr_files, outage_cooldown_seconds)
    if pid is None:
        return None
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
    pr_heads: OpenPrHeads | None = None,
    pr_files: OpenPrFiles | None = None,
    outage_cooldown_seconds: float = OUTAGE_COOLDOWN_SECONDS,
) -> dict[str, tuple[Entry, int]]:
    if not state_dir.is_dir():
        return {}
    found: dict[str, tuple[Entry, int]] = {}
    for path in sorted(state_dir.glob("flow_*_state.json")):
        item = _entry_from_state_file(
            root,
            path,
            live_keys,
            now,
            stale_seconds,
            is_dead,
            pr_heads=pr_heads,
            pr_files=pr_files,
            outage_cooldown_seconds=outage_cooldown_seconds,
        )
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
