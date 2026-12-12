import contextlib
import re
import time
from dataclasses import dataclass
from pathlib import Path

import clean_workspace
from clean_workspace_common import (
    ATTEMPT_LOG,
    CLOSED_BEAN_STATUSES,
    DEFAULT_TODO_RECENT_HOURS,
    RUN_LOCK_PREFIX,
    _read_checkpoint_json,
    _read_text_or_empty,
)
from clean_workspace_flows import (
    _expand_slugs,
    _has_active_or_parked_checkpoint,
    _is_live_runner,
    _is_run_lock_held,
    _lock_raw_slugs,
    _names_slug_in_flow_command,
    _worktree_slugs,
)


@dataclass(frozen=True)
class TodoProtection:
    slugs: set[str]
    bean_ids: set[str]
    referencing_texts: list[str]
    commands: list[str]
    recent_after: float
    live_bean_ids: frozenset[str] = frozenset()


def _flow_commands(commands: list[str]) -> list[str]:
    flow_markers = ("run_holon_flow.py", "holon flow", "holon-flow", "watch_limits.py", "sandbox_executor")
    return [
        command
        for command in commands
        if "clean_workspace.py" not in command and any(marker in command for marker in flow_markers)
    ]


def _bean_ids_in_flow_commands(commands: list[str]) -> set[str]:
    bean_ids: set[str] = set()
    for command in _flow_commands(commands):
        bean_ids.update(re.findall(r"--bean[= ]+([0-9]{4})(?![0-9])", command))
        bean_ids.update(re.findall(r"intent-([0-9]{4})-", command))
    return bean_ids


def _checkpoint_texts(wt_path: Path) -> list[str]:
    flow_dir = wt_path / ".holon" / "flow"
    if not flow_dir.is_dir():
        return []
    return [_read_text_or_empty(cp) for cp in sorted(flow_dir.glob("checkpoint-*.json"))]


def _protect_repo_flows(repo_dir: Path, commands: list[str], raw_slugs: set[str], referencing_texts: list[str]) -> None:
    bare_dir = repo_dir / ".git"
    if bare_dir.is_dir():
        for lock_path in sorted(bare_dir.glob(f"{RUN_LOCK_PREFIX}*.lock")):
            if _is_run_lock_held(lock_path):
                referencing_texts.append(_read_text_or_empty(lock_path))
                raw_slugs.update(_lock_raw_slugs(lock_path))
    for wt_dir in sorted(repo_dir.iterdir()):
        if not wt_dir.is_dir() or wt_dir.name in (".git", "main"):
            continue
        slugs = _worktree_slugs(wt_dir)
        if _has_active_or_parked_checkpoint(wt_dir) or _is_live_runner(bare_dir, wt_dir, slugs, commands=commands):
            raw_slugs.update(slugs)
            referencing_texts.extend(_checkpoint_texts(wt_dir))


def _intent_bean_ids_for_slugs(root: Path, slugs: set[str]) -> set[str]:
    todo_dir = root / "todo"
    if not todo_dir.is_dir():
        return set()
    return {
        intent_path.name.removeprefix("intent-")[:4]
        for intent_path in todo_dir.glob("intent-[0-9][0-9][0-9][0-9]-*")
        if _todo_candidate_slugs(intent_path) & slugs
    }


def _todo_protection(root: Path, recent_hours: float, commands: list[str] | None = None) -> TodoProtection:
    commands = clean_workspace._list_process_commands() if commands is None else commands
    raw_slugs: set[str] = set()
    referencing_texts: list[str] = []
    if _has_active_or_parked_checkpoint(root):
        raw_slugs.update(_worktree_slugs(root))
        referencing_texts.extend(_checkpoint_texts(root))
    apps_root = root / "apps"
    if apps_root.is_dir():
        for repo_dir in sorted(apps_root.iterdir()):
            if repo_dir.is_dir():
                _protect_repo_flows(repo_dir, commands, raw_slugs, referencing_texts)
    slugs = _expand_slugs(raw_slugs)
    bean_ids = _bean_ids_in_flow_commands(commands) | _intent_bean_ids_for_slugs(root, slugs)
    return TodoProtection(
        slugs=slugs,
        bean_ids=bean_ids | _open_bean_ids(root),
        live_bean_ids=frozenset(bean_ids),
        referencing_texts=referencing_texts,
        commands=commands,
        recent_after=time.time() - recent_hours * 3600,
    )


def bean_status(root: Path, bean_id: str) -> str | None:
    for bean_path in sorted((root / ".beans").glob(f"*-{bean_id}--*.md")):
        match = re.search(r"^status:\s*(\S+)", _read_text_or_empty(bean_path), re.MULTILINE)
        if match:
            return match.group(1).strip("'\"")
    return None


def _open_bean_ids(root: Path) -> set[str]:
    open_ids: set[str] = set()
    beans_dir = root / ".beans"
    if not beans_dir.is_dir():
        return open_ids
    for bean_path in beans_dir.glob("*-[0-9][0-9][0-9][0-9]--*.md"):
        match = re.search(r"-([0-9]{4})--", bean_path.name)
        status = re.search(r"^status:\s*(\S+)", _read_text_or_empty(bean_path), re.MULTILINE)
        if match and (not status or status.group(1).strip("'\"") not in CLOSED_BEAN_STATUSES):
            open_ids.add(match.group(1))
    return open_ids


def _todo_candidate_slugs(todo_path: Path) -> set[str]:
    raw: set[str] = set()
    stem = re.sub(r"\.log(\.attempt\d+)?$", "", todo_path.name)
    stem = stem.removesuffix(todo_path.suffix) if stem == todo_path.name else stem
    for prefix in ("intent-", "flow-"):
        stem = stem.removeprefix(prefix)
    if stem:
        raw.add(stem)
        if stem.startswith("modified-"):
            raw.add(stem.removeprefix("modified-"))
        without_bean = re.sub(r"^\d+-", "", stem)
        if without_bean:
            raw.add(without_bean)
    if todo_path.suffix == ".json":
        data = _read_checkpoint_json(todo_path)
        if data and isinstance(data.get("slug"), str) and data["slug"].strip():
            raw.add(data["slug"].strip())
    return _expand_slugs(raw)


def _is_recently_modified(todo_path: Path, recent_after: float) -> bool:
    try:
        return todo_path.stat().st_mtime > recent_after
    except OSError:
        return True


def _is_protected_todo_file(todo_path: Path, protection: TodoProtection) -> bool:
    if _is_recently_modified(todo_path, protection.recent_after):
        return True
    if any(todo_path.name in text for text in protection.referencing_texts):
        return True
    if set(re.findall(r"(?<![0-9])[0-9]{4}(?![0-9])", todo_path.name)) & protection.bean_ids:
        return True
    candidates = _todo_candidate_slugs(todo_path)
    if candidates & protection.slugs:
        return True
    for command in protection.commands:
        if "clean_workspace.py" in command:
            continue
        if re.search(rf"(?<![\w.-]){re.escape(todo_path.name)}(?![\w.-])", command):
            return True
        if any(_names_slug_in_flow_command(command, slug) for slug in candidates):
            return True
    return False


def _is_transient_todo_file(item: Path) -> bool:
    if not item.is_file():
        return False
    if item.name.startswith("intent-") or ATTEMPT_LOG.search(item.name):
        return True
    return item.suffix in (".tmp", ".log", ".bak")


def clean_todo_files(
    root: Path, dry_run: bool, recent_hours: float = DEFAULT_TODO_RECENT_HOURS, commands: list[str] | None = None
) -> tuple[list[str], list[str]]:
    todo_dir = root / "todo"
    purged: list[str] = []
    preserved: list[str] = []

    if not todo_dir.exists() or not todo_dir.is_dir():
        return purged, preserved

    protection = _todo_protection(root, recent_hours, commands=commands)
    for item in sorted(todo_dir.iterdir()):
        if item.name == ".gitkeep" or item.name.startswith("bean-triage-"):
            preserved.append(item.name)
            continue

        if not _is_transient_todo_file(item) or _is_protected_todo_file(item, protection):
            preserved.append(item.name)
            continue

        if dry_run:
            purged.append(f"[dry-run] {item.name}")
        else:
            with contextlib.suppress(OSError):
                item.unlink()
                purged.append(item.name)

    return purged, preserved


def _flow_todo_candidates(todo_dir: Path, slugs: set[str]) -> tuple[list[Path], set[str]]:
    expanded = _expand_slugs(slugs)
    flow_files: list[Path] = []
    bean_ids: set[str] = set()
    for item in sorted(todo_dir.iterdir()):
        if not item.is_file():
            continue
        is_log = item.name.startswith("flow-") and (item.suffix == ".log" or ATTEMPT_LOG.search(item.name))
        is_intent = re.match(r"^intent-([0-9]{4})-", item.name) and item.suffix == ".json"
        if (is_log or is_intent) and _todo_candidate_slugs(item) & expanded:
            flow_files.append(item)
            if is_intent:
                bean_ids.add(item.name[len("intent-") : len("intent-") + 4])
    return flow_files, bean_ids


def clean_flow_todo_files(
    root: Path,
    slugs: set[str],
    dry_run: bool,
    recent_hours: float = DEFAULT_TODO_RECENT_HOURS,
    commands: list[str] | None = None,
) -> tuple[list[str], list[str]]:
    removed: list[str] = []
    kept: list[str] = []
    todo_dir = root / "todo"
    if not slugs or not todo_dir.is_dir():
        return removed, kept
    protection = _todo_protection(root, recent_hours, commands=commands)
    for slug in sorted(slugs):
        slug_removed, slug_kept = _clean_one_flow_todo(root, todo_dir, slug, dry_run, recent_hours, protection)
        removed += slug_removed
        kept += slug_kept
    return removed, kept


def _bean_coverage_files(todo_dir: Path, bean_ids: set[str]) -> list[Path]:
    return [
        item
        for bean_id in sorted(bean_ids)
        for item in sorted(todo_dir.glob(f"intent-coverage-{bean_id}*.json"))
        if re.match(rf"^intent-coverage-{bean_id}(?![0-9])", item.name)
    ]


def _flow_todo_keep_reason(
    root: Path, item: Path, recent_hours: float, protection: TodoProtection, live_bean: set[str]
) -> str | None:
    bean_match = re.match(r"^intent-(?:coverage-)?([0-9]{4})", item.name)
    status = bean_status(root, bean_match.group(1)) if bean_match else None
    if bean_match and status not in CLOSED_BEAN_STATUSES:
        return f"bean {bean_match.group(1)} is {status or 'missing'}"
    if _is_recently_modified(item, protection.recent_after):
        return f"modified within {recent_hours:g}h"
    if live_bean or _is_protected_todo_file(item, protection):
        return "referenced by a live or parked flow or held lock"
    return None


def _clean_one_flow_todo(
    root: Path, todo_dir: Path, slug: str, dry_run: bool, recent_hours: float, protection: TodoProtection
) -> tuple[list[str], list[str]]:
    removed: list[str] = []
    kept: list[str] = []
    flow_files, bean_ids = _flow_todo_candidates(todo_dir, {slug})
    live_bean = bean_ids & protection.live_bean_ids
    for item in flow_files + _bean_coverage_files(todo_dir, bean_ids):
        reason = _flow_todo_keep_reason(root, item, recent_hours, protection, live_bean)
        if reason:
            kept.append(f"{item.name} ({reason})")
        elif dry_run:
            removed.append(f"[dry-run] {item.name}")
        else:
            try:
                item.unlink()
                removed.append(item.name)
            except OSError as error:
                kept.append(f"{item.name} (could not remove: {error})")
    return removed, kept
