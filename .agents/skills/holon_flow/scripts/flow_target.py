from __future__ import annotations

import re
from pathlib import Path

NEW_SCOPE_ENTRY = re.compile(r"\s*\(([^)]*)\)\s*$")
PROBED_ENTRIES_SHOWN = 5


def scope_path(entry: str) -> str:
    return NEW_SCOPE_ENTRY.sub("", entry).strip()


def is_new_scope_entry(entry: str) -> bool:
    note = NEW_SCOPE_ENTRY.search(entry)
    return note is not None and re.search(r"\bnew\b", note.group(1), re.I) is not None


def existing_scope_files(scope: object) -> list[str]:
    if not isinstance(scope, list):
        return []
    return [scope_path(entry) for entry in scope if isinstance(entry, str) and not is_new_scope_entry(entry)]


def scope_probe_root(target_worktree: Path) -> Path:
    target = target_worktree.resolve()
    main_worktree = target.parent / "main"
    if not target.exists() and target.name.startswith("flow-") and main_worktree.exists():
        return main_worktree
    return target


def target_repository_name(target_worktree: Path) -> str:
    target = target_worktree.resolve()
    if target.name == "main" or target.name.startswith("flow-"):
        return target.parent.name
    return target.name


def target_description(target_worktree: Path) -> str:
    return f"Resolved target repository: {target_repository_name(target_worktree)} ({target_worktree.resolve()})"


def scope_entry_fits(candidate: Path) -> bool:
    # why: an intent may create every file it names without marking it new, so an existing parent directory also fits
    return candidate.exists() or candidate.parent.is_dir()


def target_mismatch_refusal(scope: object, target_worktree: Path) -> str | None:
    expected = existing_scope_files(scope)
    if not expected:
        return None
    root = scope_probe_root(target_worktree)
    if any(scope_entry_fits(root / entry) for entry in expected):
        return None
    shown = ", ".join(expected[:PROBED_ENTRIES_SHOWN])
    return (
        f"None of the intent's existing scope files is present in the resolved target worktree {root} "
        f"(repository {target_repository_name(target_worktree)}; looked for: {shown}). The intent most likely belongs "
        "to another repository: pass --target-worktree with that repository's main worktree "
        "(for example --target-worktree apps/holon-coherence/main)."
    )
