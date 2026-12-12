import contextlib
import errno
import fcntl
import json
import os
import re
from pathlib import Path

import clean_workspace
from clean_workspace_common import RUN_LOCK_PREFIX, _read_checkpoint_json, format_rel

_SLUG_INVALID_RE = re.compile(r"[^A-Za-z0-9_-]+")
_PATH_NAME_CHARS = r"\w.+@~\-"


def _sanitize_slug(slug: str) -> str:
    return _SLUG_INVALID_RE.sub("-", slug.strip()).strip("-") or "task"


def _truncate_slug(slug: str, limit: int = 32) -> str:
    if len(slug) <= limit:
        return slug
    head = slug[: limit + 1]
    cut = head[:limit] if "-" not in head[1:] else head[: head.rindex("-")]
    return cut[:limit].rstrip("-") or slug[:limit]


def _names_worktree_in_command(command: str, wt_path: Path) -> bool:
    if "clean_workspace.py" in command:
        return False
    candidates = {str(wt_path).rstrip("/"), os.path.abspath(wt_path).rstrip("/"), str(wt_path.resolve()).rstrip("/")}
    return any(
        re.search(rf"(?<![{_PATH_NAME_CHARS}/]){re.escape(path)}(?![{_PATH_NAME_CHARS}])", command)
        for path in candidates
        if path
    )


def _names_slug_in_flow_command(command: str, slug: str) -> bool:
    if not slug or "clean_workspace.py" in command:
        return False
    flow_markers = ("run_holon_flow.py", "holon flow", "holon-flow", "watch_limits.py", "sandbox_executor")
    if not any(marker in command for marker in flow_markers):
        return False
    for token in (slug, f"flow-{slug}", f"intent-{slug}", f"checkpoint-{slug}"):
        if re.search(rf"(?<![A-Za-z0-9_-]){re.escape(token)}(?![A-Za-z0-9_-])", command):
            return True
    return False


def _is_run_lock_held(lock_path: Path) -> bool:
    if not lock_path.is_file():
        return False
    try:
        fd = os.open(lock_path, os.O_RDONLY)
    except OSError:
        return False
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except OSError as exc:
        if exc.errno in (errno.EAGAIN, errno.EWOULDBLOCK, errno.EACCES):
            return True
        return True
    else:
        with contextlib.suppress(OSError):
            fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    finally:
        os.close(fd)


def _checkpoint_admission_blocked(data: dict) -> bool:
    ctx = data.get("context")
    candidates = (data.get("admission"), ctx.get("admission") if isinstance(ctx, dict) else None)
    return any(
        isinstance(adm, dict) and (adm.get("status") == "blocked" or adm.get("state") == "blocked")
        for adm in candidates
    )


def _checkpoint_is_completed(data: dict) -> bool:
    if _checkpoint_admission_blocked(data):
        return False
    if data.get("current_stage") == "completed" or data.get("status") == "completed":
        return True
    completed_stages = data.get("completed_stages")
    return isinstance(completed_stages, list) and "calibrate" in completed_stages


def _has_active_or_parked_checkpoint(wt_path: Path, pr_state: str | None = None) -> bool:
    flow_dir = wt_path / ".holon" / "flow"
    if not flow_dir.is_dir():
        return False
    checkpoints = sorted(flow_dir.glob("checkpoint-*.json"))
    if not checkpoints:
        return False
    for cp in checkpoints:
        data = _read_checkpoint_json(cp)
        if data is None:
            return True
        if _checkpoint_admission_blocked(data):
            return True
        if not _checkpoint_is_completed(data) and pr_state not in ("MERGED", "CLOSED"):
            return True
    return False


def _expand_slugs(raw: set[str]) -> set[str]:
    expanded: set[str] = set()
    for slug in raw:
        if slug:
            expanded.add(slug)
            expanded.add(_sanitize_slug(slug))
            expanded.add(_truncate_slug(slug))
            expanded.add(_sanitize_slug(_truncate_slug(slug)))
    return expanded


def _worktree_slugs(wt_path: Path, branch_name: str | None = None) -> set[str]:
    raw: set[str] = set()
    if wt_path.name.startswith("flow-"):
        raw.add(wt_path.name.removeprefix("flow-"))
    else:
        raw.add(wt_path.name)
    flow_dir = wt_path / ".holon" / "flow"
    if flow_dir.is_dir():
        for cp in sorted(flow_dir.glob("checkpoint-*.json")):
            raw.add(cp.stem.removeprefix("checkpoint-"))
            data = _read_checkpoint_json(cp)
            if data and isinstance(data.get("intent_slug"), str) and data["intent_slug"].strip():
                raw.add(data["intent_slug"].strip())
    if branch_name:
        if branch_name.startswith("flow-"):
            raw.add(branch_name.removeprefix("flow-"))
        else:
            match = re.match(r"^I-[0-9]+-([^/]+)", branch_name)
            if match:
                raw.add(match.group(1))
    return _expand_slugs(raw)


def _has_held_run_lock(bare_dir: Path, wt_path: Path, slugs: set[str]) -> bool:
    if not bare_dir.is_dir():
        return False
    checked: set[Path] = set()
    for slug in slugs:
        lock_path = bare_dir / f"{RUN_LOCK_PREFIX}{slug}.lock"
        checked.add(lock_path)
        if _is_run_lock_held(lock_path):
            return True
    abs_wt = os.path.abspath(wt_path)
    resolved_wt = str(wt_path.resolve())
    for lock_path in sorted(bare_dir.glob(f"{RUN_LOCK_PREFIX}*.lock")):
        if lock_path in checked or not _is_run_lock_held(lock_path):
            continue
        try:
            data = json.loads(lock_path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            continue
        if not isinstance(data, dict):
            continue
        lock_wt = data.get("worktree")
        lock_slug = data.get("slug")
        if isinstance(lock_wt, str) and (
            os.path.abspath(lock_wt) in (abs_wt, resolved_wt) or str(Path(lock_wt).resolve()) == resolved_wt
        ):
            return True
        if isinstance(lock_slug, str) and (lock_slug in slugs or _sanitize_slug(lock_slug) in slugs):
            return True
    return False


def _is_live_runner(
    bare_dir: Path,
    wt_path: Path,
    slugs: set[str] | None = None,
    commands: list[str] | None = None,
) -> bool:
    candidate_slugs = slugs if slugs is not None else _worktree_slugs(wt_path)
    if _has_held_run_lock(bare_dir, wt_path, candidate_slugs):
        return True
    process_commands = clean_workspace._list_process_commands() if commands is None else commands
    for command in process_commands:
        if _names_worktree_in_command(command, wt_path):
            return True
        if any(_names_slug_in_flow_command(command, slug) for slug in candidate_slugs):
            return True
    return False


def _lock_raw_slugs(lock_path: Path) -> set[str]:
    raw = {lock_path.stem.removeprefix(RUN_LOCK_PREFIX)}
    data = _read_checkpoint_json(lock_path)
    if data and isinstance(data.get("slug"), str) and data["slug"].strip():
        raw.add(data["slug"].strip())
    return raw


def _run_lock_slugs(lock_path: Path) -> set[str]:
    raw = _lock_raw_slugs(lock_path)
    return _expand_slugs(raw)


def _unlink_if_unheld(lock_path: Path, dry_run: bool) -> bool:
    try:
        fd = os.open(lock_path, os.O_RDWR)
    except OSError:
        return False
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return False
        try:
            if os.stat(lock_path).st_ino != os.fstat(fd).st_ino:
                return False
            if not dry_run:
                # why: unlinking while we hold the flock lets a runner that opened the old inode detect the swap
                os.unlink(lock_path)
            return True
        except OSError:
            return False
        finally:
            with contextlib.suppress(OSError):
                fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def prune_stale_run_locks(root: Path, dry_run: bool) -> tuple[list[str], list[str]]:
    pruned: list[str] = []
    kept: list[str] = []
    apps_root = root / "apps"
    if not apps_root.is_dir():
        return pruned, kept
    commands = clean_workspace._list_process_commands()
    for repo_dir in sorted(apps_root.iterdir()):
        bare_dir = repo_dir / ".git"
        if not bare_dir.is_dir():
            continue
        for lock_path in sorted(bare_dir.glob(f"{RUN_LOCK_PREFIX}*.lock")):
            label = format_rel(lock_path, root)
            slugs = _run_lock_slugs(lock_path)
            named_by_runner = any(_names_slug_in_flow_command(command, slug) for command in commands for slug in slugs)
            if named_by_runner or not _unlink_if_unheld(lock_path, dry_run):
                kept.append(label)
                continue
            pruned.append(f"[dry-run] {label}" if dry_run else label)
    return pruned, kept
