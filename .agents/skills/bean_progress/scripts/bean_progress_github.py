from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from typing import Any

from bean_progress_merge_ready import _calibration_added, _compare_files, is_merge_ready, summarize_checks
from bean_progress_models import PullRequestInfo, RepoTarget

OPEN_PR_FIELDS = (
    "number,title,url,headRefName,mergeable,isDraft,reviews,comments,statusCheckRollup,"
    "mergeStateStatus,headRefOid,baseRefOid,files,commits"
)


CLOSED_PR_FIELDS = "number,title,url,headRefName,state"


def _distinct_github_repos(repos: list[RepoTarget]) -> list[tuple[RepoTarget, str]]:
    seen_gh: set[str] = set()
    distinct: list[tuple[RepoTarget, str]] = []
    for repo in repos:
        if not repo.github_repo or repo.github_repo in seen_gh:
            continue
        seen_gh.add(repo.github_repo)
        distinct.append((repo, repo.github_repo))
    return distinct


def _gh_pr_list(github_repo: str, filters: list[str], fields: str, timeout: int) -> list[Any]:
    try:
        proc = subprocess.run(
            ["gh", "pr", "list", "--repo", github_repo, *filters, "--json", fields],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        raw_list = json.loads(proc.stdout) if proc.returncode == 0 and proc.stdout.strip() else []
    except (OSError, subprocess.SubprocessError, ValueError):
        return []
    return raw_list if isinstance(raw_list, list) else []


def _open_pr_info(repo_name: str, github_repo: str, item: dict[str, Any]) -> PullRequestInfo:
    return PullRequestInfo(
        repo_name=repo_name,
        number=int(item["number"]),
        title=str(item.get("title") or ""),
        url=str(item.get("url") or ""),
        head_ref_name=str(item.get("headRefName") or ""),
        mergeable=str(item.get("mergeable") or ""),
        is_draft=bool(item.get("isDraft")),
        reviews_count=len(item.get("reviews") or []),
        comments_count=len(item.get("comments") or []),
        ci_summary=summarize_checks(item.get("statusCheckRollup")),
        merge_ready=is_merge_ready(
            item,
            lambda base, head: _compare_files(github_repo, base, head),
            lambda base, head: _calibration_added(github_repo, base, head),
        ),
    )


def fetch_open_prs(repos: list[RepoTarget], *, no_gh: bool = False) -> list[PullRequestInfo]:
    if no_gh:
        return []

    prs: list[PullRequestInfo] = []
    for repo, github_repo in _distinct_github_repos(repos):
        raw_list = _gh_pr_list(github_repo, ["--state", "open"], OPEN_PR_FIELDS, 15)
        prs.extend(_open_pr_info(repo.name, github_repo, item) for item in raw_list if isinstance(item, dict))
    return prs


def _closed_pr_info(repo_name: str, state: str, item: dict[str, Any]) -> PullRequestInfo:
    return PullRequestInfo(
        repo_name=repo_name,
        number=item["number"],
        title=str(item.get("title") or ""),
        url=str(item.get("url") or ""),
        head_ref_name=str(item.get("headRefName") or ""),
        mergeable="",
        is_draft=False,
        reviews_count=0,
        comments_count=0,
        ci_summary="",
        state=str(item.get("state") or state).upper(),
    )


def fetch_closed_prs(repos: list[RepoTarget], *, no_gh: bool = False) -> list[PullRequestInfo]:
    if no_gh:
        return []
    found: list[PullRequestInfo] = []
    for repo, github_repo in _distinct_github_repos(repos):
        for state in ("merged", "closed"):
            raw_list = _gh_pr_list(github_repo, ["--state", state, "--limit", "100"], CLOSED_PR_FIELDS, 20)
            found.extend(
                _closed_pr_info(repo.name, state, item)
                for item in raw_list
                if isinstance(item, dict) and isinstance(item.get("number"), int)
            )
    return found


def make_pr_state_lookup(repos: list[RepoTarget]) -> Callable[[str, int], str | None]:
    github = {r.name: r.github_repo for r in repos}
    cache: dict[tuple[str, int], str | None] = {}

    def lookup(repo_name: str, number: int) -> str | None:
        key = (repo_name, number)
        if key in cache:
            return cache[key]
        state: str | None = None
        repo = github.get(repo_name)
        if repo:
            try:
                proc = subprocess.run(
                    ["gh", "pr", "view", str(number), "--repo", repo, "--json", "state", "--jq", ".state"],
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    state = proc.stdout.strip().upper()
            except (OSError, subprocess.SubprocessError):
                state = None
        cache[key] = state
        return state

    return lookup
