from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path

from harness_shell import gh, git_stdout
from launch_readiness_paths import kept, parse_touch_set

GITHUB_ORIGIN = re.compile(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$")
PLAN_BRANCH = re.compile(r"^I-(\d+)-(?P<slug>.+)/P-(\d+)-[^/]+/_$")
PR_LIMIT = "300"


class GhFailure(RuntimeError):
    pass


def github_repo(worktree: Path) -> str | None:
    url = git_stdout(worktree, "remote", "get-url", "origin")
    match = GITHUB_ORIGIN.search(url.strip()) if url else None
    return match.group(1) if match else None


def names_slug(ref: str, slug: str) -> bool:
    return re.search(rf"(^|[-/]){re.escape(slug)}($|/)", ref) is not None


def pull_requests(repo: str) -> list[dict]:
    listed = gh(
        "pr",
        "list",
        "--repo",
        repo,
        "--state",
        "all",
        "--limit",
        PR_LIMIT,
        "--json",
        "number,headRefName,state",
        error=GhFailure,
    )
    try:
        return json.loads(listed)
    except ValueError as error:
        raise GhFailure(f"gh pr list returned unreadable JSON: {error}") from error


def pr_files(repo: str, number: int) -> set[str]:
    return kept(gh("pr", "diff", str(number), "--repo", repo, "--name-only", error=GhFailure).splitlines())


def latest_plan_branch(worktree: Path, slug: str) -> str | None:
    refs = git_stdout(worktree, "for-each-ref", "--format=%(refname:short)", "refs/heads/") or ""
    plans = []
    for ref in refs.split():
        match = PLAN_BRANCH.match(ref)
        if match and match.group("slug") == slug:
            plans.append((int(match.group(1)), int(match.group(3)), ref))
    return max(plans)[2] if plans else None


def plan_touch_set(worktree: Path, slug: str) -> set[str] | None:
    branch = latest_plan_branch(worktree, slug)
    if branch is None:
        return None
    intent_dir, plan_name = branch.split("/")[0], branch.split("/")[1]
    plan_file = f"plans/{intent_dir}/{plan_name}.md"
    markdown = git_stdout(worktree, "show", f"{branch}:{plan_file}")
    touch_set = parse_touch_set(markdown) if markdown else set()
    return touch_set or None


def diff_files(worktree: Path) -> set[str]:
    base = git_stdout(worktree, "merge-base", "origin/main", "HEAD")
    if not base:
        return set()
    return kept((git_stdout(worktree, "diff", "--name-only", base.strip()) or "").splitlines())


def flow_holdings(worktree: Path) -> tuple[str, set[str]]:
    slug = worktree.name.removeprefix("flow-")
    touch_set = plan_touch_set(worktree, slug)
    if touch_set is not None:
        return "plan touch set", touch_set
    return "diff vs origin/main", diff_files(worktree)


def finished(slug: str, prs: list[dict]) -> bool:
    own = [pr for pr in prs if names_slug(pr.get("headRefName", ""), slug)]
    return bool(own) and all(pr.get("state") != "OPEN" for pr in own)


def holders(
    local: Path | None, repo: str, exclude_slugs: Iterable[str], skip_prs: Iterable[int] = ()
) -> dict[str, set[str]]:
    excluded = [slug for slug in exclude_slugs if slug]
    skipped = set(skip_prs)
    prs = pull_requests(repo)
    held = _open_pr_holdings(repo, prs, excluded, skipped)
    skipped_heads = [pr.get("headRefName", "") for pr in prs if pr.get("number") in skipped]
    held.update(_flow_worktree_holdings(local, prs, excluded, skipped_heads))
    return held


def _counts_as_open_holder(pr: dict, excluded: list[str], skipped: set[int]) -> bool:
    head = pr.get("headRefName", "")
    if pr.get("state") != "OPEN" or pr["number"] in skipped:
        return False
    return not any(names_slug(head, s) for s in excluded)


def _open_pr_holdings(repo: str, prs: list[dict], excluded: list[str], skipped: set[int]) -> dict[str, set[str]]:
    held: dict[str, set[str]] = {}
    for pr in prs:
        if _counts_as_open_holder(pr, excluded, skipped):
            held[f"PR #{pr['number']} ({pr.get('headRefName', '')})"] = pr_files(repo, pr["number"])
    return held


def _counts_as_flow_holder(worktree: Path, prs: list[dict], excluded: list[str], skipped_heads: list[str]) -> bool:
    slug = worktree.name.removeprefix("flow-")
    if not worktree.is_dir() or slug in excluded or finished(slug, prs):
        return False
    return not any(names_slug(head, slug) for head in skipped_heads)


def _flow_worktree_holdings(
    local: Path | None, prs: list[dict], excluded: list[str], skipped_heads: list[str]
) -> dict[str, set[str]]:
    held: dict[str, set[str]] = {}
    for worktree in sorted(local.glob("flow-*")) if local else []:
        if _counts_as_flow_holder(worktree, prs, excluded, skipped_heads):
            source, files = flow_holdings(worktree)
            held[f"flow {worktree.name.removeprefix('flow-')} ({source})"] = files
    return held
