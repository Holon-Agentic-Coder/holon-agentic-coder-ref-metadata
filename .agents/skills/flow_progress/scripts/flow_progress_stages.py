from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from flow_progress_models import BRANCH_SLUG_RE, STAGE_LABELS, Blocker, LiveFlowTree, PullRequestInfo, WorktreeFlow
from flow_progress_timing import slug_aliases
from flow_progress_worktrees import _dict_field

STAGE_CELL_LIMIT = 40


GONE_SUFFIX = "; blocker gone, not resumed"


def _blocker_slug(entry: dict[str, Any]) -> str | None:
    for key in ("plan_branch", "branch", "head"):
        m = BRANCH_SLUG_RE.match(str(entry.get(key) or ""))
        if m:
            return m.group(1)
    name = Path(str(entry.get("worktree") or "")).name
    return name.removeprefix("flow-") if name.startswith("flow-") and len(name) > 5 else None


def _int_or_none(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _pull_request_blocker(
    number: int,
    issue: str | None,
    slug: str | None,
    files: list[str],
    repo_name: str,
    open_prs: list[PullRequestInfo],
    pr_state: Callable[[str, int], str | None] | None,
) -> Blocker:
    still_open = any(p.number == number for p in open_prs)
    state = None if still_open or pr_state is None else pr_state(repo_name, number)
    return Blocker("pull_request", number, issue, slug, files, state in {"MERGED", "CLOSED"}, f"#{number}")


def _open_flow_pr(slug: str | None, open_prs: list[PullRequestInfo]) -> PullRequestInfo | None:
    if not slug:
        return None
    for alias in slug_aliases(slug):
        slug_re = re.compile(rf"^I-\d+-{re.escape(alias)}/")
        found = next((p for p in open_prs if slug_re.match(p.head_ref_name)), None)
        if found is not None:
            return found
    return None


def _local_flow_blocker_name(
    flow_pr: PullRequestInfo | None, issue: str | None, slug: str | None, worktree: str
) -> str:
    if flow_pr is not None:
        return f"#{flow_pr.number} (issue #{issue})" if issue else f"#{flow_pr.number}"
    if issue:
        return f"issue #{issue}, no PR yet"
    return f"flow {slug or Path(worktree).name or 'unknown'}, no PR yet"


def _local_flow_blocker(
    worktree: str, issue: str | None, slug: str | None, files: list[str], open_prs: list[PullRequestInfo]
) -> Blocker:
    flow_pr = _open_flow_pr(slug, open_prs)
    gone = flow_pr is None and bool(worktree) and not Path(worktree).exists()
    name = _local_flow_blocker_name(flow_pr, issue, slug, worktree)
    number = flow_pr.number if flow_pr else None
    return Blocker("local_flow", number, issue, slug, files, gone, name)


def _admission_blocker(
    entry: dict[str, Any],
    repo_name: str,
    open_prs: list[PullRequestInfo],
    issue_for_slug: Callable[[str], list[str]] | None,
    pr_state: Callable[[str, int], str | None] | None,
) -> Blocker:
    number = _int_or_none(entry.get("number"))
    kind = str(entry.get("kind") or ("pull_request" if number is not None else "local_flow"))
    slug = _blocker_slug(entry)
    issues = issue_for_slug(slug) if (issue_for_slug and slug) else []
    issue = "+".join(sorted(set(issues))) or None
    files = [str(f) for f in entry.get("files") or []]
    if kind == "pull_request" and number is not None:
        return _pull_request_blocker(number, issue, slug, files, repo_name, open_prs, pr_state)
    return _local_flow_blocker(str(entry.get("worktree") or ""), issue, slug, files, open_prs)


def _blocker_key(blocker: Blocker, entry: dict[str, Any]) -> tuple[str, Any]:
    if blocker.pr is not None:
        return ("pr", blocker.pr)
    return ("flow", blocker.slug or str(entry.get("worktree") or "") or blocker.name)


def resolve_blockers(
    admission: dict[str, Any],
    repo_name: str,
    *,
    prs: Iterable[PullRequestInfo] = (),
    issue_for_slug: Callable[[str], list[str]] | None = None,
    pr_state: Callable[[str, int], str | None] | None = None,
) -> list[Blocker]:
    raw = admission.get("blocked_by")
    if not isinstance(raw, list):
        return []
    open_prs = [p for p in prs if p.repo_name == repo_name]
    found: dict[tuple[str, Any], Blocker] = {}
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        blocker = _admission_blocker(entry, repo_name, open_prs, issue_for_slug, pr_state)
        key = _blocker_key(blocker, entry)
        if key not in found:
            found[key] = blocker
        else:
            found[key].files = list(dict.fromkeys(found[key].files + blocker.files))
    return list(found.values())


def _blocked_stage(wt: WorktreeFlow, blockers: list[Blocker] | None, live: LiveFlowTree | None) -> str:
    if blockers is None:
        blockers = resolve_blockers(wt.admission, wt.repo_name)
    if not blockers:
        return "Stage 3 (Blocked: overlap)"
    names = ", ".join(b.name for b in blockers)
    suffix = GONE_SUFFIX if live is None and all(b.gone for b in blockers) else ""
    return f"Stage 3 (Blocked: {names}{suffix})"


def _compact_stage(stage: str, blockers: list[Blocker], live: LiveFlowTree | None) -> str:
    if len(stage) <= STAGE_CELL_LIMIT or len(blockers) < 2:
        return stage
    suffix = GONE_SUFFIX if live is None and all(b.gone for b in blockers) else ""
    return f"Stage 3 (Blocked: {blockers[0].name} +{len(blockers) - 1} more{suffix})"


def _stage_status(stage_results: dict[str, Any], stage: str) -> Any:
    return _dict_field(stage_results, stage).get("status")


LIVE_ROLE_STAGES = {
    "intent-creator": "Stage 1 (Intent)",
    "intent": "Stage 1 (Intent)",
    "planner": "Stage 2 (Plan)",
    "plan": "Stage 2 (Plan)",
    "executor": "Stage 3 (Executing)",
    "conflict-resolver": "Stage 4 (Resolving conflict)",
}


def _live_stage(wt: WorktreeFlow | None, live: LiveFlowTree | None, blockers: list[Blocker] | None) -> str | None:
    if live is None:
        return None
    if live.docker_role in {"review-loop", "review"} or (
        live.docker_role is None and (live.docker_resolve or live.docker_iteration is not None)
    ):
        mode = "Resolve" if live.docker_resolve else "Review"
        iter_part = f" iter {live.docker_iteration}" if live.docker_iteration is not None else ""
        return f"Stage 4 ({mode}{iter_part})"
    if live.docker_role in LIVE_ROLE_STAGES:
        return LIVE_ROLE_STAGES[live.docker_role]
    if wt and wt.admission.get("state") == "blocked":
        return _blocked_stage(wt, blockers, live)
    return None


def _checkpoint_stage(wt: WorktreeFlow, live: LiveFlowTree | None, blockers: list[Blocker] | None) -> str:
    sr = wt.stage_results
    rev_status = _stage_status(sr, "review")
    if _stage_status(sr, "calibrate") == "success":
        return "Stage 5 (Calibrated; review skipped)" if rev_status == "skipped" else "Stage 5 (Calibrated)"
    if wt.admission.get("state") == "blocked" and _stage_status(sr, "execute") != "success":
        return _blocked_stage(wt, blockers, live)
    if wt.current_stage == "review" and rev_status == "failed":
        if live is not None and live.kind == "running":
            return "Stage 4 (Review)"
        iter_part = f" iter {wt.review_iterations_done}" if wt.review_iterations_done else ""
        return f"Stage 4 (Halted{iter_part})"
    if wt.current_stage:
        return STAGE_LABELS.get(wt.current_stage, f"Stage ({wt.current_stage})")
    return "Not started"


def _derive_stage(
    wt: WorktreeFlow | None,
    live: LiveFlowTree | None,
    has_pr: bool,
    blockers: list[Blocker] | None = None,
) -> str:
    live_stage = _live_stage(wt, live, blockers)
    if live_stage is not None:
        return live_stage
    if wt is None:
        return "Stage 4 (Review)" if has_pr else "Not started"
    return _checkpoint_stage(wt, live, blockers)
