import contextlib
import shutil
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

import clean_workspace
from clean_workspace_common import (
    DEFAULT_ARCHIVE_RETENTION_DAYS,
    DEFAULT_TODO_RECENT_HOURS,
    FINISHED_PR_STATES,
    FLOW_STATE_FILE,
    FOREIGN_SUBAGENT_PREFIXES,
    PERMANENT_SUBAGENT_FILES,
    PR_URL,
    REPO_MAP,
    SUBAGENT_ARCHIVE_DIR,
    SUBAGENT_PR_FILE,
    _read_checkpoint_json,
    format_rel,
)
from clean_workspace_flows import _expand_slugs
from clean_workspace_todo import TodoProtection, _todo_protection


def is_permanent_subagent_file(filename: str) -> bool:
    return filename in PERMANENT_SUBAGENT_FILES


@dataclass(frozen=True)
class SubagentScope:
    only_prs: frozenset[tuple[str, str]] | None = None
    only_slugs: frozenset[str] | None = None
    keep_prs: frozenset[tuple[str, str]] = frozenset()
    keep_slugs: frozenset[str] = frozenset()

    @property
    def targeted(self) -> bool:
        return self.only_prs is not None or self.only_slugs is not None


def _subagent_dirs(root: Path) -> list[Path]:
    return [
        root / ".subagent",
        root / "apps" / "holon-agentic-coder" / "main" / ".subagent",
        root / "apps" / "holon-coherence" / "main" / ".subagent",
    ]


def _mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return time.time()


def _flow_state_pr(path: Path) -> tuple[str, str] | None:
    data = _read_checkpoint_json(path)
    if not data:
        return None
    match = PR_URL.search(str(data.get("pr_url") or ""))
    return (match.group(1), match.group(2)) if match else None


def _flow_state_is_parked(path: Path) -> bool:
    data = _read_checkpoint_json(path) or {}
    return data.get("status") in ("parked", "blocked", "running") or bool(data.get("parked_stage"))


def _is_referenced(name: str, protection: TodoProtection) -> bool:
    if any(name in text for text in protection.referencing_texts):
        return True
    return any(name in command for command in protection.commands if "clean_workspace.py" not in command)


@dataclass(frozen=True)
class _SubagentEntry:
    key: tuple[str, str] | None
    slug: str | None
    tracked: bool


def _is_sweepable_subagent_file(item: Path) -> bool:
    return (
        item.is_file()
        and not is_permanent_subagent_file(item.name)
        and not item.name.startswith(FOREIGN_SUBAGENT_PREFIXES)
    )


def _subagent_entry(item: Path, scope: SubagentScope) -> _SubagentEntry | None:
    pr_match = SUBAGENT_PR_FILE.match(item.name)
    state_match = FLOW_STATE_FILE.match(item.name)
    slug = state_match.group(1) if state_match else None
    if pr_match:
        key = (pr_match.group(1), pr_match.group(2))
        if scope.only_prs is not None and key not in scope.only_prs:
            return None
        return _SubagentEntry(key=key, slug=slug, tracked=True)
    if slug is not None:
        if scope.only_slugs is not None and slug not in scope.only_slugs:
            return None
        return _SubagentEntry(key=_flow_state_pr(item), slug=slug, tracked=True)
    if scope.targeted:
        return None
    return _SubagentEntry(key=None, slug=None, tracked=False)


@dataclass
class _SubagentSweep:
    root: Path
    dry_run: bool
    pr_status_fn: Callable[[str, str], str | None]
    archive: bool
    recent_hours: float
    retention_days: int
    scope: SubagentScope
    kept: list[str]
    now_ts: float
    protection: TodoProtection
    pr_cache: dict[tuple[str, str], str | None] = field(default_factory=dict)
    processed: list[str] = field(default_factory=list)

    def pr_state(self, key: tuple[str, str]) -> str | None:
        if key not in self.pr_cache:
            self.pr_cache[key] = self.pr_status_fn(REPO_MAP.get(key[0], f"Holon-Agentic-Coder/{key[0]}"), key[1])
        return self.pr_cache[key]

    def finished_pr_verdict(self, key: tuple[str, str] | None) -> str | None:
        if key is None:
            return "no pull request recorded"
        if key in self.scope.keep_prs:
            return f"held: {key[0]}#{key[1]}"
        state = self.pr_state(key)
        return None if state in FINISHED_PR_STATES else f"{key[0]}#{key[1]} is {state or 'unknown'}"

    def flow_is_held(self, item: Path, slug: str) -> bool:
        return (
            slug in self.scope.keep_slugs
            or bool(_expand_slugs({slug}) & self.protection.slugs)
            or _flow_state_is_parked(item)
        )

    def keep_reason(self, item: Path, entry: _SubagentEntry) -> str | None:
        if _mtime(item) > self.now_ts - self.recent_hours * 3600:
            return f"modified within {self.recent_hours:g}h"
        if _is_referenced(item.name, self.protection):
            return "referenced by a live flow, lock or checkpoint"
        if entry.slug is not None and self.flow_is_held(item, entry.slug):
            return "held, live or parked flow"
        if entry.tracked:
            return self.finished_pr_verdict(entry.key)
        if _mtime(item) > self.now_ts - self.retention_days * 86400:
            return f"stray file within the {self.retention_days}d retention window"
        return None

    def sweep_file(self, item: Path, s_dir: Path) -> None:
        entry = _subagent_entry(item, self.scope)
        if entry is None:
            return
        rel_path = format_rel(item, self.root)
        reason = self.keep_reason(item, entry)
        if reason:
            self.kept.append(f"{rel_path} ({reason})")
            return
        destination = None
        if self.archive and entry.key is not None:
            destination = s_dir / f"{entry.key[0]}_pr{entry.key[1]}_archive" / item.name
        label = f"{rel_path} -> {format_rel(destination, self.root)}" if destination else rel_path
        if self.dry_run:
            self.processed.append(f"[dry-run] {label}")
            return
        self.remove_or_archive(item, destination, rel_path, label)

    def remove_or_archive(self, item: Path, destination: Path | None, rel_path: str, label: str) -> None:
        try:
            if destination:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(item), str(destination))
            else:
                item.unlink()
            self.processed.append(label)
        except OSError as error:
            self.kept.append(f"{rel_path} (could not remove: {error})")


def clean_subagent_files(
    root: Path,
    dry_run: bool,
    pr_status_fn: Callable[[str, str], str | None] | None = None,
    archive: bool = False,
    recent_hours: float = DEFAULT_TODO_RECENT_HOURS,
    retention_days: int = DEFAULT_ARCHIVE_RETENTION_DAYS,
    scope: SubagentScope | None = None,
    kept: list[str] | None = None,
    commands: list[str] | None = None,
    now_ts: float | None = None,
) -> list[str]:
    subagent_sweep = _SubagentSweep(
        root=root,
        dry_run=dry_run,
        pr_status_fn=pr_status_fn or clean_workspace.get_pr_status_by_number,
        archive=archive,
        recent_hours=recent_hours,
        retention_days=retention_days,
        scope=scope or SubagentScope(),
        kept=kept if kept is not None else [],
        now_ts=time.time() if now_ts is None else now_ts,
        protection=_todo_protection(root, recent_hours, commands=commands),
    )
    for s_dir in _subagent_dirs(root):
        if not s_dir.is_dir():
            continue
        for item in sorted(s_dir.iterdir()):
            if _is_sweepable_subagent_file(item):
                subagent_sweep.sweep_file(item, s_dir)
    return subagent_sweep.processed


def _is_archive_bundle(item: Path) -> bool:
    return (
        item.is_dir()
        and SUBAGENT_ARCHIVE_DIR.match(item.name) is not None
        and not item.name.startswith(FOREIGN_SUBAGENT_PREFIXES)
    )


def _expired_archived_files(bundle: Path, cutoff_ts: float) -> Iterator[Path]:
    for archived_file in sorted(bundle.iterdir()):
        if not archived_file.is_file() or is_permanent_subagent_file(archived_file.name):
            continue
        try:
            mtime = archived_file.stat().st_mtime
        except OSError:
            continue
        if mtime < cutoff_ts:
            yield archived_file


def _prune_archive_bundle(bundle: Path, root: Path, cutoff_ts: float, dry_run: bool, pruned: list[str]) -> None:
    for archived_file in _expired_archived_files(bundle, cutoff_ts):
        rel_file = format_rel(archived_file, root)
        if dry_run:
            pruned.append(f"[dry-run] {rel_file}")
            continue
        with contextlib.suppress(OSError):
            archived_file.unlink()
            pruned.append(rel_file)

    if not dry_run:
        with contextlib.suppress(OSError):
            if not any(bundle.iterdir()):
                bundle.rmdir()


def prune_archived_subagent_bundles(
    root: Path,
    dry_run: bool,
    retention_days: int = DEFAULT_ARCHIVE_RETENTION_DAYS,
    now_ts: float | None = None,
) -> list[str]:
    if now_ts is None:
        now_ts = time.time()
    cutoff_ts = now_ts - (retention_days * 86400)

    pruned: list[str] = []
    for s_dir in _subagent_dirs(root):
        if not s_dir.is_dir():
            continue
        for item in sorted(s_dir.iterdir()):
            if _is_archive_bundle(item):
                _prune_archive_bundle(item, root, cutoff_ts, dry_run, pruned)

    return pruned
