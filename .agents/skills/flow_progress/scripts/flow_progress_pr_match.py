from __future__ import annotations

import re

from flow_progress_models import CHILD_RE, PullRequestInfo, WorktreeFlow
from flow_progress_timing import _truncate, slug_aliases


def _match_pr_by_slug(slug: str, scoped: list[PullRequestInfo]) -> PullRequestInfo | None:
    for alias in slug_aliases(slug):
        slug_re = re.compile(rf"^I-\d+-{re.escape(alias)}/")
        for pr in scoped:
            if slug_re.match(pr.head_ref_name):
                return pr
    return None


def _match_pr_by_issue(issue_nums: list[str], scoped: list[PullRequestInfo]) -> PullRequestInfo | None:
    for inum in issue_nums:
        esc = re.escape(inum)
        num_re = re.compile(rf"(?<!\d){esc}(?!\d)")
        title_re = re.compile(rf"(?:#|issue\s+#?|bean\s+){esc}(?!\d)", re.IGNORECASE)
        for pr in scoped:
            if num_re.search(pr.head_ref_name) or title_re.search(pr.title):
                return pr
    return None


def _match_pr_for_unit(
    wt: WorktreeFlow | None,
    slug: str | None,
    issue_nums: list[str],
    prs: list[PullRequestInfo],
    *,
    repo_name: str | None = None,
) -> PullRequestInfo | None:
    target_repo = repo_name or (wt.repo_name if wt else None)
    scoped = [p for p in prs if p.repo_name == target_repo] if target_repo else prs
    if (
        wt
        and wt.execution_branch
        and (found := next((p for p in scoped if p.head_ref_name == wt.execution_branch), None))
    ):
        return found
    if slug and (found := _match_pr_by_slug(slug, scoped)) is not None:
        return found
    return _match_pr_by_issue(issue_nums, scoped)


def _active_child_position(wt: WorktreeFlow) -> tuple[int, str, int | None] | None:
    total = max([len(wt.children), *(c["index"] for c in wt.children)]) or None
    for branch in (wt.intent_branch, wt.plan_branch, wt.execution_branch):
        m = CHILD_RE.search(branch or "")
        if m:
            return int(m.group(1)), m.group(2), total
    pending = [c for c in wt.children if not c["merged"]]
    if wt.children and pending:
        first = min(pending, key=lambda c: c["index"])
        return first["index"], first["slug"], total
    return None


def _split_stage(stage: str, info: tuple[int, str, int | None]) -> str:
    num, child_slug, total = info
    label = f"child {num}{f' of {total}' if total else ''}: {_truncate(child_slug, 22)}".rstrip(": ")
    m = re.match(r"^Stage (\d) \((.*)\)$", stage)
    if not m:
        return f"{stage} ({label})"
    inner = m.group(2)
    if inner in {"Intent", "Plan", "Execute", "Calibrate"}:
        return f"Stage {m.group(1)} ({label})"
    return f"Stage {m.group(1)} ({label}; {inner})"


def _is_child_head(head: str) -> bool:
    return bool(CHILD_RE.search(head))


def _split_prs(
    wt: WorktreeFlow, info: tuple[int, str, int | None], prs: list[PullRequestInfo]
) -> tuple[PullRequestInfo | None, list[PullRequestInfo]]:
    slug_re = re.compile(rf"^I-\d+-{re.escape(wt.slug)}/")
    mine = [p for p in prs if p.repo_name == wt.repo_name and slug_re.match(p.head_ref_name)]
    parents = [p for p in mine if not _is_child_head(p.head_ref_name)]
    active = [p for p in mine if f"--{info[0]}-" in p.head_ref_name]
    preferred = parents or active or mine
    return (preferred[0] if preferred else None), mine


def _merged_children(wt: WorktreeFlow, closed_prs: list[PullRequestInfo]) -> list[int]:
    slug_re = re.compile(rf"^I-\d+-{re.escape(wt.slug)}/")
    nums = {c["pr_number"] for c in wt.children if c["merged"] and c["pr_number"]}
    nums |= {
        p.number
        for p in closed_prs
        if p.state == "MERGED"
        and p.repo_name == wt.repo_name
        and slug_re.match(p.head_ref_name)
        and _is_child_head(p.head_ref_name)
    }
    return sorted(nums)


def _final_pr(wt: WorktreeFlow, closed_prs: list[PullRequestInfo]) -> PullRequestInfo | None:
    slug_re = re.compile(rf"^I-\d+-{re.escape(wt.slug)}/")
    hits = [
        p
        for p in closed_prs
        if p.repo_name == wt.repo_name
        and not _is_child_head(p.head_ref_name)
        and (p.head_ref_name == wt.execution_branch or slug_re.match(p.head_ref_name))
    ]
    return max(hits, key=lambda p: p.number, default=None)
