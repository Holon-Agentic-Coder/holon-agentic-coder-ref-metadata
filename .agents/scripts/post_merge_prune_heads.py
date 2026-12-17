from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import clean_workspace
from harness_shell import git
from post_merge_prune_intents import (
    INTENT_SEGMENT,
    base_slug,
    intent_segment,
    local_branches,
    origin_branches,
    worktrees,
)
from post_merge_prune_superseded import PruneContext, PruneOutcome, dedup_positive_ints

NEVER_DELETED = frozenset({"main", "master", "HEAD"})
PROTO_STEM = re.compile(r"^proto(?:type)?-(.+)$")
LEADING_NUMBER = re.compile(r"^(\d+)(?:-(.*))?$")
PROJECT_PREFIX = re.compile(r"^(?:hac|coh)-")


def _local_tip(repo: Path, branch: str) -> str | None:
    done = git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", check=False)
    return done.stdout.strip() or None if done.returncode == 0 else None


def _origin_tip(repo: Path, branch: str) -> str | None:
    done = git(repo, "ls-remote", "--heads", "origin", f"refs/heads/{branch}", check=False)
    first = done.stdout.split(None, 1)
    return first[0] if done.returncode == 0 and first else None


def _is_protected(github: Any, branch: str) -> bool:
    check = getattr(github, "branch_protected", None)
    return bool(check(branch)) if callable(check) else False


def _keep_reason(place: str, branch: str, tip: str, oid: str, live: set[str]) -> str | None:
    if place == "local" and branch in live:
        return "backs a live worktree"
    if tip != oid:
        return f"tip {tip[:9]} is not the PR head {oid[:9]}"
    return None


def _remove_head(context: PruneContext, outcome: PruneOutcome, number: int, place: str, branch: str) -> None:
    args = ("branch", "-D", branch) if place == "local" else ("push", "origin", "--delete", branch)
    if git(context.repo, *args, check=False).returncode != 0:
        print(f"HEAD FAILED: could not delete {place} {branch} (PR #{number})")
        outcome.failed = True
    else:
        print(f"HEAD DELETED: {place} {branch} (PR #{number})")


def _delete_one(context: PruneContext, outcome: PruneOutcome, number: int, branch: str, oid: str) -> None:
    live = {name for _, name in worktrees(context.repo)}
    tips = (("local", _local_tip(context.repo, branch)), ("origin", _origin_tip(context.repo, branch)))
    for place, tip in tips:
        if tip is None:
            continue
        reason = _keep_reason(place, branch, tip, oid, live)
        if reason:
            print(f"HEAD KEPT: {place} {branch} (PR #{number}): {reason}")
        elif context.args.dry_run:
            print(f"would delete merged head {place} {branch} (PR #{number})")
        else:
            _remove_head(context, outcome, number, place, branch)


def prune_merged_heads(context: PruneContext, outcome: PruneOutcome) -> None:
    for number in dedup_positive_ints(context.args.prs):
        pull = context.cached_pull(number)
        branch = str(pull.get("headRefName") or "")
        if pull.get("state") != "MERGED" or not branch:
            continue
        if branch in NEVER_DELETED or _is_protected(context.github, branch):
            print(f"HEAD KEPT: {branch} (PR #{number}): protected")
            continue
        if branch not in {*local_branches(context.repo), *origin_branches(context.repo)}:
            continue
        oid = str(pull.get("headRefOid") or "")
        if not oid:
            print(f"HEAD KEPT: {branch} (PR #{number}): the pull request reports no headRefOid")
            continue
        _delete_one(context, outcome, number, branch, oid)


def proto_keys(name: str) -> tuple[int | None, str] | None:
    match = PROTO_STEM.match(name)
    if match is None:
        return None
    number_match = LEADING_NUMBER.match(match.group(1))
    if number_match is None:
        return None, PROJECT_PREFIX.sub("", match.group(1))
    return int(number_match.group(1)), PROJECT_PREFIX.sub("", number_match.group(2) or "")


def merged_flow_slugs(context: PruneContext) -> set[str]:
    slugs: set[str] = set()
    for number in dedup_positive_ints(context.args.prs):
        pull = context.cached_pull(number)
        prefix = intent_segment(str(pull.get("headRefName") or ""))
        match = INTENT_SEGMENT.match(prefix.rstrip("/")) if prefix else None
        if match and pull.get("state") == "MERGED":
            slugs.add(PROJECT_PREFIX.sub("", base_slug(match.group(2))))
    return slugs


def _issue_closed(github: Any, number: int) -> bool:
    state = getattr(github, "issue_state", None)
    return callable(state) and state(number) == "CLOSED"


def _save_patch(place: Path, backup_dir: Path) -> Path | None:
    patch = git(place, "diff", "HEAD", check=False).stdout
    untracked = git(place, "ls-files", "--others", "--exclude-standard", check=False).stdout
    if not (patch or untracked):
        return None
    backup_dir.mkdir(parents=True, exist_ok=True)
    target = backup_dir / f"{place.name}-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}.patch"
    target.write_text(patch + untracked)
    return target


def _proto_reason(context: PruneContext, name: str, merged_slugs: set[str]) -> str | None:
    keys = proto_keys(name)
    if keys is None:
        return None
    number, stem = keys
    if number is not None and _issue_closed(context.github, number):
        return f"issue {number} is closed"
    return f"flow {stem} merged" if stem and stem in merged_slugs else None


def _remove_proto(context: PruneContext, outcome: PruneOutcome, place: Path, branch: str, reason: str) -> None:
    saved = _save_patch(place, context.args.backup_dir)
    if saved is not None:
        print(f"PROTO SAVED: {saved}")
    if git(context.repo, "worktree", "remove", "--force", str(place), check=False).returncode != 0:
        print(f"PROTO FAILED: could not remove {place.name}")
        outcome.failed = True
        return
    print(f"PROTO REMOVED: {place.name} ({reason})")
    if branch.startswith("proto"):
        git(context.repo, "branch", "-d", branch, check=False)


def prune_proto_worktrees(context: PruneContext, outcome: PruneOutcome, processes: Sequence[str]) -> None:
    repo, merged_slugs = Path(context.repo), merged_flow_slugs(context)
    for place, branch in worktrees(repo):
        reason = None if place.resolve() == repo.resolve() else _proto_reason(context, place.name, merged_slugs)
        if reason is None:
            continue
        if any(clean_workspace._names_worktree_in_command(command, place) for command in processes):
            print(f"PROTO KEPT: {place.name}: a live process names it")
        elif context.args.dry_run:
            print(f"would remove proto worktree {place.name} ({reason})")
        else:
            _remove_proto(context, outcome, place, branch, reason)


__all__ = ["prune_merged_heads", "prune_proto_worktrees", "proto_keys"]
