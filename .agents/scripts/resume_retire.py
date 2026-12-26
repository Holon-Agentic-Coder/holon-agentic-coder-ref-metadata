from __future__ import annotations

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from harness_shell import failure_text, git, git_checked, git_stdout, run_captured

REMOTE_TIMEOUT_SECONDS = 60


class PlanRetireFailed(RuntimeError):
    pass


@dataclass(frozen=True)
class RetiringPlan:
    branch: str
    local: str
    tracked: str
    published: str

    @property
    def tips(self) -> list[str]:
        return [tip for tip in dict.fromkeys((self.local, self.published, self.tracked)) if tip]


def _remote(repo_dir: Path, *arguments: str) -> str:
    try:
        done = run_captured(["git", "-C", str(repo_dir), *arguments], timeout=REMOTE_TIMEOUT_SECONDS)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise PlanRetireFailed(str(error)) from error
    if done.returncode != 0:
        raise PlanRetireFailed(f"git {' '.join(arguments)} failed: {failure_text(done)}")
    return done.stdout


def _step(repo_dir: Path, *arguments: str) -> None:
    git_checked(repo_dir, *arguments, error=PlanRetireFailed)


def _tip(repo_dir: Path, ref: str) -> str:
    return (git_stdout(repo_dir, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}") or "").strip()


def _published_tip(repo_dir: Path, branch: str) -> str:
    listed = _remote(repo_dir, "ls-remote", "origin", f"refs/heads/{branch}").split()
    if not listed:
        return ""
    if not _tip(repo_dir, listed[0]):
        _remote(repo_dir, "fetch", "--quiet", "--no-tags", "origin", f"refs/heads/{branch}")
        if not _tip(repo_dir, listed[0]):
            raise PlanRetireFailed(f"origin moved {branch} while it was read; start again")
    return listed[0]


def _own_head(repo_dir: Path) -> str:
    return (git_stdout(repo_dir, "symbolic-ref", "--quiet", "HEAD") or "").strip()


def _read_plan(repo_dir: Path, branch: str, has_origin: bool) -> RetiringPlan:
    holder = (git_stdout(repo_dir, "for-each-ref", "--format=%(worktreepath)", f"refs/heads/{branch}") or "").strip()
    if holder and _own_head(repo_dir) != f"refs/heads/{branch}":
        raise PlanRetireFailed(f"{branch} is checked out in another worktree, {holder}; nothing was deleted")
    return RetiringPlan(
        branch,
        _tip(repo_dir, f"refs/heads/{branch}"),
        _tip(repo_dir, f"refs/remotes/origin/{branch}"),
        _published_tip(repo_dir, branch) if has_origin else "",
    )


def _back_up(repo_dir: Path, slug: str, plan: RetiringPlan) -> list[str]:
    name = f"refs/backup/{slug}/{plan.branch.removesuffix('/_').rpartition('/')[2]}"
    messages = []
    for tip in plan.tips:
        ref = name if _tip(repo_dir, name) in ("", tip) else f"{name}-{tip[:12]}"
        _step(repo_dir, "update-ref", ref, tip)
        messages.append(f"backed up {plan.branch} ({tip[:12]}) to {ref}")
    return messages


def _delete_on_origin(repo_dir: Path, plans: Sequence[RetiringPlan]) -> list[str]:
    published = [plan for plan in plans if plan.published]
    if not published:
        return []
    # why: the lease deletes only the backed-up commit, and atomic keeps every branch when origin refuses one
    leases = [f"--force-with-lease=refs/heads/{plan.branch}:{plan.published}" for plan in published]
    _remote(
        repo_dir,
        "push",
        "--quiet",
        "--atomic",
        *leases,
        "origin",
        *(f":refs/heads/{plan.branch}" for plan in published),
    )
    return [f"deleted origin branch {plan.branch}" for plan in published]


def _delete_locally(repo_dir: Path, plans: Sequence[RetiringPlan]) -> list[str]:
    messages = []
    for plan in plans:
        if _own_head(repo_dir) == f"refs/heads/{plan.branch}":
            _step(repo_dir, "checkout", "--quiet", "--detach")
        if plan.local:
            _step(repo_dir, "update-ref", "-d", f"refs/heads/{plan.branch}", plan.local)
            messages.append(f"deleted local branch {plan.branch}")
        if _tip(repo_dir, f"refs/remotes/origin/{plan.branch}"):
            _step(repo_dir, "update-ref", "-d", f"refs/remotes/origin/{plan.branch}")
    return messages


def retire_plan_branches(repo_dir: Path, slug: str, branches: Sequence[str]) -> list[str]:
    has_origin = git(repo_dir, "remote", "get-url", "origin").returncode == 0
    plans = [_read_plan(repo_dir, branch, has_origin) for branch in dict.fromkeys(branches)]
    messages = [f"plan branch {plan.branch} is already gone; nothing to retire" for plan in plans if not plan.tips]
    present = [plan for plan in plans if plan.tips]
    for plan in present:
        messages += _back_up(repo_dir, slug, plan)
    messages += _delete_on_origin(repo_dir, present)
    return messages + _delete_locally(repo_dir, present)
