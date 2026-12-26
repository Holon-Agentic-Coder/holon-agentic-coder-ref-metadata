from __future__ import annotations

import re
import shlex
import subprocess
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from harness_shell import git, git_stdout, run_captured

RECORDED_KEYS = ("plan_branch", "execution_branch")
REMOTE_TIMEOUT_SECONDS = 60


def recorded_branches(checkpoint_data: Mapping[str, Any]) -> list[str]:
    context = checkpoint_data.get("context")
    sources = [context if isinstance(context, Mapping) else {}, checkpoint_data]
    found = [str(source.get(key) or "") for key in RECORDED_KEYS for source in sources]
    return list(dict.fromkeys(branch for branch in found if branch))


def branches_on_origin(worktree: Path, branches: Iterable[str]) -> set[str] | None:
    patterns = [f"refs/heads/{branch}" for branch in branches]
    try:
        listed = run_captured(
            ["git", "-C", str(worktree), "ls-remote", "--heads", "origin", *patterns], timeout=REMOTE_TIMEOUT_SECONDS
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if listed.returncode != 0:
        return None
    return {line.partition("\t")[2].removeprefix("refs/heads/") for line in listed.stdout.splitlines()}


def _commit_of(worktree: Path, ref: str) -> str | None:
    return git_stdout(worktree, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")


def backup_ref(worktree: Path, branch: str) -> str | None:
    branch_id = branch.removesuffix("/_").rpartition("/")[2]
    listed = git_stdout(worktree, "for-each-ref", "--sort=-committerdate", "--format=%(refname)", "refs/backup/")
    named = re.compile(rf"/{re.escape(branch_id)}(?:-[0-9a-f]{{12}})?(?:/_)?$")
    return next((ref for ref in (listed or "").splitlines() if named.search(ref)), None)


def _missing_branch_message(worktree: Path, branch: str) -> str:
    push = f"git -C {shlex.quote(str(worktree))} push origin"
    local, tracked = f"refs/heads/{branch}", f"refs/remotes/origin/{branch}"
    backup = backup_ref(worktree, branch)
    named_backup = f"its backup is {backup}" if backup else "it has no backup ref"
    if _commit_of(worktree, local):
        state, source = "exists only locally", local
    elif _commit_of(worktree, tracked):
        state, source = "was deleted on origin and is only left as a tracking ref", tracked
    else:
        state, source = "exists neither locally nor on origin", backup
    remedy = (
        f"restore it with: {push} {shlex.quote(f'{source}:{local}')}"
        if source
        else "no ref holds its commit; look for it with: git fsck --lost-found"
    )
    return (
        f"Refused (recorded-branch-missing): the checkpoint names branch '{branch}', which {state}; "
        f"{named_backup}; {remedy}"
    )


def missing_branch_refusals(
    worktree: Path, checkpoint_data: Mapping[str, Any], retired: Iterable[str] = ()
) -> list[str]:
    exempt = set(retired)
    recorded = [branch for branch in recorded_branches(checkpoint_data) if branch not in exempt]
    if not recorded or git(worktree, "remote", "get-url", "origin").returncode != 0:
        return []
    published = branches_on_origin(worktree, recorded)
    if published is None:
        # why: an unreachable origin is no proof that a branch is gone, so only what git knows locally decides
        published = {
            branch
            for branch in recorded
            if _commit_of(worktree, f"refs/remotes/origin/{branch}") or _commit_of(worktree, f"refs/heads/{branch}")
        }
    return [_missing_branch_message(worktree, branch) for branch in recorded if branch not in published]
