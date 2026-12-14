from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

from harness_shell import git, git_stdout


def clean_slug(slug: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_\-]+", "-", slug.strip()).strip("-") or "flow"


def _worktree_pair(target_worktree: Path, slug: str) -> tuple[Path, Path] | None:
    resolved = target_worktree.resolve()
    if resolved.name == "main":
        return resolved, resolved.parent / f"flow-{clean_slug(slug)}"
    if resolved.name.startswith("flow-"):
        return resolved.parent / "main", resolved
    return None


def _git_repo_for_fetch(main_wt: Path, flow_wt: Path) -> Path | None:
    for candidate in (main_wt, flow_wt):
        if (candidate / ".git").exists():
            return candidate
    return None


def _fetch_base(git_wt: Path, base_branch: str) -> bool:
    origin_ref = f"refs/remotes/origin/{base_branch}"
    fetched = git(git_wt, "fetch", "origin", base_branch)
    if fetched.returncode == 0:
        return True
    return git_stdout(git_wt, "rev-parse", "--verify", "-q", origin_ref) is not None


def _fast_forward_to_base(flow_wt: Path, slug: str, origin_ref: str) -> bool:
    branch = git_stdout(flow_wt, "symbolic-ref", "--short", "-q", "HEAD")
    if branch and branch.strip():
        return git(flow_wt, "merge", "--ff-only", origin_ref).returncode == 0
    return git(flow_wt, "checkout", "-B", f"flow-{clean_slug(slug)}", origin_ref).returncode == 0


def refresh_stale_flow_worktree(
    target_worktree: Path,
    slug: str,
    base_branch: str = "main",
    dry_run: bool = False,
    log: Callable[[str], None] = print,
) -> bool:
    if dry_run:
        return False
    pair = _worktree_pair(target_worktree, slug)
    if pair is None:
        return False
    main_wt, flow_wt = pair
    git_wt = _git_repo_for_fetch(main_wt, flow_wt)
    if git_wt is None or not _fetch_base(git_wt, base_branch):
        return False
    if not (flow_wt.is_dir() and (flow_wt / ".git").exists()):
        return False
    origin_ref = f"refs/remotes/origin/{base_branch}"
    origin_sha = git_stdout(flow_wt, "rev-parse", "--verify", "-q", origin_ref)
    head_sha = git_stdout(flow_wt, "rev-parse", "--verify", "-q", "HEAD")
    if not origin_sha or not head_sha or origin_sha.strip() == head_sha.strip():
        return False
    status = git_stdout(flow_wt, "status", "--porcelain")
    if status is None or status.strip():
        return False
    if git(flow_wt, "merge-base", "--is-ancestor", "HEAD", origin_ref).returncode != 0:
        return False
    if not _fast_forward_to_base(flow_wt, slug, origin_ref):
        return False
    log(f"Fast-forwarded stale flow worktree {flow_wt} to origin/{base_branch} ({origin_sha.strip()[:8]}).")
    return True
