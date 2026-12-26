from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from harness_shell import git_stdout
from launch_readiness_paths import generated
from planned_paths import NotUnderstood, loosely_named, named_paths, normalised, touch_set_lines, touch_set_paths
from resume_plan import mapping_field, recorded_plan_branch

INTENT_LISTS = ("scope", "touch_set", "scope_expansion", "scope_expansions", "required_files")
PLAN_LEDGERS = ("holon-knowledge/ledger/plans.jsonl", "holon-knowledge/ledger/pending/plans")


def plan_refs(worktree: Path, plan_branch: str) -> list[str]:
    refs = [f"refs/heads/{plan_branch}", f"refs/remotes/origin/{plan_branch}"] if plan_branch else []
    return [ref for ref in refs if git_stdout(worktree, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")]


def _entry_paths(entry: object) -> set[str]:
    named = entry.get("path") if isinstance(entry, Mapping) else entry
    if not isinstance(named, str) or not named.strip():
        raise NotUnderstood(str(entry))
    return named_paths(named)


def _listed(source: Mapping[str, Any], field: str) -> set[str]:
    listed = source.get(field)
    if listed is None:
        return set()
    if not isinstance(listed, list):
        raise NotUnderstood(f"{field} is not a list")
    return set().union(*map(_entry_paths, listed))


def _intent_paths(intent: Mapping[str, Any] | None, checkpoint_data: Mapping[str, Any]) -> set[str]:
    context = mapping_field(checkpoint_data, "context")
    intent_stage = mapping_field(mapping_field(mapping_field(context, "stage_results"), "intent"), "payload")
    sources = (
        intent or {},
        mapping_field(context, "intent_data"),
        mapping_field(checkpoint_data, "intent_data"),
        mapping_field(intent_stage, "intent"),
    )
    found = set().union(*(_listed(source, field) for source in sources for field in INTENT_LISTS))
    return found | _listed(context, "review_scope_paths")


def _row_paths(row: Mapping[str, Any]) -> set[str]:
    listed = row.get("touch_set")
    if not isinstance(listed, list):
        return set()
    paths = [entry.get("path") if isinstance(entry, Mapping) else entry for entry in listed]
    return {normalised(path) for path in paths} if all(isinstance(path, str) and path for path in paths) else set()


def recorded_touch_set(worktree: Path, ref: str, plan_id: str) -> set[str]:
    found: set[str] = set()
    for line in (git_stdout(worktree, "grep", "-h", "-F", plan_id, ref, "--", *PLAN_LEDGERS) or "").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("plan_id") == plan_id:
            found |= _row_paths(row)
    return found


def _tree_names(worktree: Path, ref: str) -> set[str]:
    return set((git_stdout(worktree, "ls-tree", "-r", "-t", "-z", "--name-only", ref) or "").split("\0")) - {""}


def _with_shortened_names(tree: set[str], names: set[str]) -> set[str]:
    # why: a plan may name a file without its directory, so a name that is no path in the tree holds at any depth
    return names | {f"**/{name}" for name in names if name.rstrip("/") not in tree}


def _plan_paths(worktree: Path, ref: str, plan_branch: str) -> set[str]:
    parts = plan_branch.removesuffix("/_").split("/")
    tree = _tree_names(worktree, ref)
    found: set[str] = set()
    for depth in range(2, len(parts) + 1):
        rel = f"plans/{'/'.join(parts[:depth])}.md"
        markdown = git_stdout(worktree, "show", f"{ref}:{rel}") or ""
        recorded = recorded_touch_set(worktree, ref, parts[depth - 1])
        written = set().union(*map(loosely_named, touch_set_lines(markdown) or []))
        if not recorded and depth == len(parts):
            try:
                written |= touch_set_paths(markdown, tree)
            except NotUnderstood as error:
                raise NotUnderstood(f"{rel}: {error}") from error
        found |= recorded | _with_shortened_names(tree, written)
    return found


def planned_paths(
    worktree: Path, intent: Mapping[str, Any] | None, checkpoint_data: Mapping[str, Any], changed: Iterable[str]
) -> set[str]:
    plan_branch = recorded_plan_branch(checkpoint_data)
    refs = plan_refs(worktree, plan_branch)
    if not refs or "/" not in plan_branch.removesuffix("/_"):
        raise NotUnderstood(f"the plan branch '{plan_branch}' could not be read")
    planned = set().union(*(_plan_paths(worktree, ref, plan_branch) for ref in refs))
    return planned | _intent_paths(intent, checkpoint_data) | {path for path in changed if not generated(path)}


def plan_text_commits(worktree: Path, plan_branch: str) -> list[str]:
    rel = f"plans/{plan_branch.removesuffix('/_')}.md"
    # why: main may have been merged into the plan branch after the plan was written, so its text sets the start too
    commits = [
        (git_stdout(worktree, "log", "-1", "--no-merges", "--format=%H", ref, "--", rel) or "").strip()
        for ref in plan_refs(worktree, plan_branch)
    ]
    return [commit for commit in commits if commit]
