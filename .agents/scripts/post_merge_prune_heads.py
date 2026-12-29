from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import clean_workspace
from cleanup_backup import BackupFailed, backup_stamp, bundle_refs, delete_on_origin, origin_tips, save_worktree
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
PULL_WORKTREE = re.compile(r"^pr(\d+)-")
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
    ref = f"refs/heads/{branch}" if place == "local" else f"refs/remotes/origin/{branch}"
    target = context.args.backup_dir / f"{branch.replace('/', '-')}-{place}-{backup_stamp()}.bundle"
    tips = origin_tips(context.repo, [branch])
    try:
        bundle_refs(context.repo, [ref], target)
    except BackupFailed as error:
        print(f"BACKUP FAILED: {place} {branch} (PR #{number}): {error}; nothing of it is deleted")
        outcome.failed = True
        return
    context.guard.require_no_live_flow()
    if place == "local":
        deleted = git(context.repo, "branch", "-D", branch, check=False).returncode == 0
    else:
        deleted = delete_on_origin(context.repo, tips)
    if not deleted:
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
        if context.handled_prefix_ok.get(intent_segment(branch) or "") is False:
            print(f"HEAD KEPT: {branch} (PR #{number}): its intent was refused or could not be backed up")
            continue
        open_card = context.open_card(number)
        if open_card is not None:
            print(f"HEAD KEPT: {branch} (PR #{number}): {open_card}")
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
        if match and pull.get("state") == "MERGED" and context.open_card(number) is None:
            slugs.add(PROJECT_PREFIX.sub("", base_slug(match.group(2))))
    return slugs


def _issue_closed(github: Any, number: int) -> bool:
    state = getattr(github, "issue_state", None)
    return callable(state) and state(number) == "CLOSED"


def _merged_pull_reason(context: PruneContext, name: str) -> str | None:
    match = PULL_WORKTREE.match(name)
    number = int(match.group(1)) if match else 0
    if number not in context.args.prs or context.cached_pull(number).get("state") != "MERGED":
        return None
    return f"PR #{number} merged" if context.open_card(number) is None else None


def _leftover_reason(context: PruneContext, name: str, merged_slugs: set[str]) -> str | None:
    keys = proto_keys(name)
    if keys is None:
        return _merged_pull_reason(context, name)
    number, stem = keys
    if number is not None:
        return f"issue {number} is closed" if _issue_closed(context.github, number) else None
    return f"flow {stem} merged" if stem and stem in merged_slugs else None


def _remove_proto(context: PruneContext, outcome: PruneOutcome, place: Path, branch: str, reason: str) -> None:
    try:
        save_worktree(place, context.args.backup_dir, context.guard.baseline_dir, backup_stamp())
    except BackupFailed as error:
        print(f"BACKUP FAILED: {place.name}: {error}; nothing of it is deleted")
        outcome.failed = True
        return
    context.guard.require_no_live_flow()
    if git(context.repo, "worktree", "remove", "--force", str(place), check=False).returncode != 0:
        print(f"PROTO FAILED: could not remove {place.name}")
        outcome.failed = True
        return
    print(f"PROTO REMOVED: {place.name} ({reason})")
    if branch.startswith("proto"):
        context.guard.require_no_live_flow()
        git(context.repo, "branch", "-d", branch, check=False)


def prune_leftover_worktrees(context: PruneContext, outcome: PruneOutcome, processes: Sequence[str]) -> None:
    repo, merged_slugs = Path(context.repo), merged_flow_slugs(context)
    for place, branch in worktrees(repo):
        reason = None if place.resolve() == repo.resolve() else _leftover_reason(context, place.name, merged_slugs)
        if reason is None:
            continue
        if any(clean_workspace._names_worktree_in_command(command, place) for command in processes):
            print(f"PROTO KEPT: {place.name}: a live process names it")
        elif context.args.dry_run:
            print(f"would remove proto worktree {place.name} ({reason})")
        else:
            _remove_proto(context, outcome, place, branch, reason)


__all__ = ["prune_merged_heads", "prune_leftover_worktrees", "proto_keys"]
