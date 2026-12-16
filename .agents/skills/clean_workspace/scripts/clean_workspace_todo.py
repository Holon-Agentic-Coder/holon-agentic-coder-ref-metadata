import contextlib
import re
import time
from dataclasses import dataclass
from pathlib import Path

import clean_workspace
from clean_workspace_common import (
    ATTEMPT_LOG,
    CLOSED_ISSUE_STATE,
    DEFAULT_TODO_RECENT_HOURS,
    RUN_LOCK_PREFIX,
    IssueStateLookup,
    _read_checkpoint_json,
    _read_text_or_empty,
    issue_ref_from_intent,
    issue_state_via_gh,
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
    issue_numbers: set[int]
    referencing_texts: list[str]
    commands: list[str]
    recent_after: float
    live_issue_numbers: frozenset[int] = frozenset()


def _flow_commands(commands: list[str]) -> list[str]:
    flow_markers = ("run_holon_flow.py", "holon flow", "holon-flow", "watch_limits.py", "sandbox_executor")
    return [
        command
        for command in commands
        if "clean_workspace.py" not in command and any(marker in command for marker in flow_markers)
    ]


def _issue_numbers_in_flow_commands(commands: list[str]) -> set[int]:
    numbers: set[int] = set()
    for command in _flow_commands(commands):
        numbers.update(int(n) for n in re.findall(r"--issue[= ]+(?:[\w.-]+/)?[\w.-]+#([0-9]+)(?![0-9])", command))
        numbers.update(int(n) for n in re.findall(r"intent-([0-9]+)-", command))
    return numbers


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


def _intent_files(todo_dir: Path) -> list[Path]:
    return [p for p in sorted(todo_dir.glob("intent-*.json")) if not p.name.startswith("intent-coverage-")]


def _intent_issue_number(intent_path: Path) -> int | None:
    ref = issue_ref_from_intent(intent_path)
    if ref is not None:
        return ref.number
    data = _read_checkpoint_json(intent_path)
    raw = data.get("issue_number") if data else None
    if isinstance(raw, int) and not isinstance(raw, bool):
        return raw
    match = re.match(r"^intent-([0-9]+)-", intent_path.name)
    return int(match.group(1)) if match else None


def _intent_issue_numbers_for_slugs(root: Path, slugs: set[str]) -> set[int]:
    todo_dir = root / "todo"
    if not todo_dir.is_dir():
        return set()
    numbers = {_intent_issue_number(p) for p in _intent_files(todo_dir) if _todo_candidate_slugs(p) & slugs}
    return {n for n in numbers if n is not None}


def _open_issue_numbers(root: Path, lookup: IssueStateLookup) -> set[int]:
    todo_dir = root / "todo"
    if not todo_dir.is_dir():
        return set()
    open_numbers: set[int] = set()
    for intent_path in _intent_files(todo_dir):
        ref = issue_ref_from_intent(intent_path)
        if ref is not None and lookup(ref) != CLOSED_ISSUE_STATE:
            open_numbers.add(ref.number)
    return open_numbers


def issue_state_for_number(root: Path, number: int, lookup: IssueStateLookup | None = None) -> str | None:
    lookup = lookup or issue_state_via_gh
    todo_dir = root / "todo"
    refs = [issue_ref_from_intent(p) for p in _intent_files(todo_dir)] if todo_dir.is_dir() else []
    return next((lookup(ref) for ref in refs if ref is not None and ref.number == number), None)


def _todo_protection(
    root: Path,
    recent_hours: float,
    commands: list[str] | None = None,
    lookup: IssueStateLookup | None = None,
) -> TodoProtection:
    commands = clean_workspace._list_process_commands() if commands is None else commands
    lookup = lookup or issue_state_via_gh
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
    live_numbers = _issue_numbers_in_flow_commands(commands) | _intent_issue_numbers_for_slugs(root, slugs)
    return TodoProtection(
        slugs=slugs,
        issue_numbers=live_numbers | _open_issue_numbers(root, lookup),
        live_issue_numbers=frozenset(live_numbers),
        referencing_texts=referencing_texts,
        commands=commands,
        recent_after=time.time() - recent_hours * 3600,
    )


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
        without_number = re.sub(r"^\d+-", "", stem)
        if without_number:
            raw.add(without_number)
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
    if {int(n) for n in re.findall(r"(?<![0-9])[0-9]{1,6}(?![0-9])", todo_path.name)} & protection.issue_numbers:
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
    root: Path,
    dry_run: bool,
    recent_hours: float = DEFAULT_TODO_RECENT_HOURS,
    commands: list[str] | None = None,
    lookup: IssueStateLookup | None = None,
) -> tuple[list[str], list[str]]:
    todo_dir = root / "todo"
    purged: list[str] = []
    preserved: list[str] = []

    if not todo_dir.exists() or not todo_dir.is_dir():
        return purged, preserved

    protection = _todo_protection(root, recent_hours, commands=commands, lookup=lookup)
    for item in sorted(todo_dir.iterdir()):
        if item.name == ".gitkeep":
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


def _flow_todo_candidates(todo_dir: Path, slugs: set[str]) -> tuple[list[Path], set[int]]:
    expanded = _expand_slugs(slugs)
    flow_files: list[Path] = []
    numbers: set[int] = set()
    for item in sorted(todo_dir.iterdir()):
        if not item.is_file():
            continue
        is_log = item.name.startswith("flow-") and (item.suffix == ".log" or ATTEMPT_LOG.search(item.name))
        is_intent = re.match(r"^intent-(?!coverage-)", item.name) and item.suffix == ".json"
        if (is_log or is_intent) and _todo_candidate_slugs(item) & expanded:
            flow_files.append(item)
            number = _intent_issue_number(item) if is_intent else None
            if number is not None:
                numbers.add(number)
    return flow_files, numbers


def clean_flow_todo_files(
    root: Path,
    slugs: set[str],
    dry_run: bool,
    recent_hours: float = DEFAULT_TODO_RECENT_HOURS,
    commands: list[str] | None = None,
    lookup: IssueStateLookup | None = None,
) -> tuple[list[str], list[str]]:
    removed: list[str] = []
    kept: list[str] = []
    todo_dir = root / "todo"
    if not slugs or not todo_dir.is_dir():
        return removed, kept
    protection = _todo_protection(root, recent_hours, commands=commands, lookup=lookup)
    for slug in sorted(slugs):
        slug_removed, slug_kept = _clean_one_flow_todo(todo_dir, slug, dry_run, recent_hours, protection, lookup)
        removed += slug_removed
        kept += slug_kept
    return removed, kept


def _issue_coverage_files(todo_dir: Path, numbers: set[int]) -> list[Path]:
    matched = [
        (item, re.match(r"^intent-coverage-0*([0-9]+)(?![0-9])", item.name))
        for item in todo_dir.glob("intent-coverage-*.json")
    ]
    return sorted(item for item, match in matched if match and int(match.group(1)) in numbers)


def _flow_todo_keep_reason(
    item: Path,
    recent_hours: float,
    protection: TodoProtection,
    live_issue: bool,
    states: dict[int, str | None],
) -> str | None:
    number_match = re.match(r"^intent-(?:coverage-)?([0-9]+)", item.name)
    number = int(number_match.group(1)) if number_match else _intent_issue_number(item)
    state = states.get(number) if number is not None else None
    if number is not None and state != CLOSED_ISSUE_STATE:
        return f"issue {number} is {state.lower() if state else 'unresolved'}"
    if _is_recently_modified(item, protection.recent_after):
        return f"modified within {recent_hours:g}h"
    if live_issue or _is_protected_todo_file(item, protection):
        return "referenced by a live or parked flow or held lock"
    return None


def _clean_one_flow_todo(
    todo_dir: Path,
    slug: str,
    dry_run: bool,
    recent_hours: float,
    protection: TodoProtection,
    lookup: IssueStateLookup | None,
) -> tuple[list[str], list[str]]:
    removed: list[str] = []
    kept: list[str] = []
    flow_files, numbers = _flow_todo_candidates(todo_dir, {slug})
    lookup = lookup or issue_state_via_gh
    states = {number: issue_state_for_number(todo_dir.parent, number, lookup) for number in numbers}
    live_issue = bool(numbers & protection.live_issue_numbers)
    for item in flow_files + _issue_coverage_files(todo_dir, numbers):
        reason = _flow_todo_keep_reason(item, recent_hours, protection, live_issue, states)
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
