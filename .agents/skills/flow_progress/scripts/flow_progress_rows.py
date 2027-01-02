from __future__ import annotations

import re
from collections.abc import Callable
from datetime import UTC, datetime

from flow_progress_cells import (
    _attempt_rank,
    _card_fallback_note,
    _derive_agent_model,
    _derive_last_activity,
    _derive_live_runner,
    _derive_notes,
    _derive_pr_ci,
)
from flow_progress_models import (
    MERGED_STAGE,
    SLOT_CARD_RE,
    InFlightRow,
    IntentMapping,
    LiveFlowTree,
    ProjectCard,
    PullRequestInfo,
    WorktreeFlow,
)
from flow_progress_pr_match import (
    _active_child_position,
    _final_pr,
    _is_child_head,
    _match_pr_for_unit,
    _merged_children,
)
from flow_progress_project import normalize_issue_num
from flow_progress_row_index import (
    _final_pr_cells,
    _live_bucket,
    _RowIndex,
    _worktree_blockers,
    _worktree_candidate_issues,
    _worktree_pr,
    _worktree_stage_cells,
    _worktree_title,
)
from flow_progress_stages import _derive_stage
from flow_progress_timing import _truncate, branch_started, format_duration, root_slug_of, slug_aliases

PR_TITLE_ISSUE_RE = re.compile(r"(?:#|issue\s+#?)(\d+)", re.IGNORECASE)


def _worktree_row(index: _RowIndex, wt: WorktreeFlow) -> InFlightRow | None:
    cand_issues = _worktree_candidate_issues(index, wt)
    if cand_issues is None:
        return None
    split = _active_child_position(wt)
    pr = _worktree_pr(index, wt, split, cand_issues)
    live = index.resolve_live(wt)
    final = None if pr else _final_pr(wt, index.closed_prs)
    merged_kids = _merged_children(wt, index.closed_prs) if split else []
    group_cards = index.group_cards(cand_issues, wt.repo_name)
    index.claim(wt.repo_name, cand_issues, pr)
    index.used_worktrees.add(str(wt.path))
    blockers = _worktree_blockers(index, wt)
    stage_cells = _worktree_stage_cells(wt, live, pr, split, blockers, group_cards, merged_kids)
    cells = _final_pr_cells(stage_cells, final, live)
    agent, model = _derive_agent_model(wt, live)
    return InFlightRow(
        issue_nums=cand_issues,
        target=wt.repo_name,
        title=_truncate(_worktree_title(wt, group_cards)),
        stage=cells.stage,
        pr_ci=cells.pr_ci,
        mergeable_now=bool(pr and pr.merge_ready),
        live_runner=_derive_live_runner(wt, live),
        live=bool(live and live.kind == "running"),
        notes=cells.notes,
        sort_bucket=_live_bucket(live),
        time_in_stage="—"
        if cells.stale or cells.stage == "Not started"
        else format_duration(wt.stage_started, index.now),
        total_time=format_duration(wt.flow_started, index.now),
        source=wt.dir_name,
        rank=_attempt_rank(wt, live, pr),
        agent=agent,
        model=model,
        last_activity=_derive_last_activity(wt, live, index.now),
        stage_compact=cells.stage_compact,
        blockers=blockers if cells.stage.startswith("Stage 3 (Blocked") else [],
        slug=wt.slug,
        distinct=bool(live or pr or cells.stale),
    )


def _live_already_covered(index: _RowIndex, live: LiveFlowTree) -> bool:
    if live.worktree_path and live.worktree_path in index.used_worktrees:
        return True
    if not live.slug:
        return False
    for alias in slug_aliases(live.slug):
        covering = index.wt_by_slug.get(alias)
        if covering is not None and str(covering.path) in index.used_worktrees:
            return True
    return index.is_slug_completed_only(live.slug)


def _live_target(pr: PullRequestInfo | None, group_cards: list[ProjectCard]) -> str:
    if pr:
        return pr.repo_name
    return group_cards[0].repo_name if group_cards else "HAC"


def _live_candidate_issues(index: _RowIndex, live: LiveFlowTree) -> list[str] | None:
    nums = live.issue_nums + index.active_issues_for(live.slug or "")
    cand_issues = sorted({n for n in nums if not index.is_closed(n)})
    if live.issue_nums and not cand_issues:
        return None
    return cand_issues


def _live_row(index: _RowIndex, live: LiveFlowTree) -> InFlightRow | None:
    if _live_already_covered(index, live):
        return None
    cand_issues = _live_candidate_issues(index, live)
    if cand_issues is None:
        return None
    unclaimed = [p for p in index.prs if (p.repo_name, p.number) not in index.used_prs]
    pr = _match_pr_for_unit(None, live.slug, cand_issues, unclaimed)
    group_cards = index.group_cards(cand_issues, pr.repo_name if pr else None)
    target = _live_target(pr, group_cards)
    index.claim(target, cand_issues, pr)
    agent, model = _derive_agent_model(None, live)
    return InFlightRow(
        issue_nums=cand_issues,
        target=target,
        title=_truncate(group_cards[0].title if group_cards else (live.slug or "active flow")),
        stage=_derive_stage(None, live, pr is not None),
        pr_ci=_derive_pr_ci(pr),
        mergeable_now=bool(pr and pr.merge_ready),
        live_runner=_derive_live_runner(None, live),
        live=live.kind == "running",
        notes=_derive_notes(group_cards, None, pr, live),
        sort_bucket=0 if live.kind == "running" else 1,
        total_time=format_duration(branch_started(pr.head_ref_name) if pr else None, index.now),
        source=f"live PID {live.root_pid}",
        slug=live.slug or "",
        distinct=True,
        rank=_attempt_rank(None, live, pr),
        agent=agent,
        model=model,
        last_activity=_derive_last_activity(None, live, index.now),
    )


def _pr_fallback_issues(index: _RowIndex, pr: PullRequestInfo, pr_slug: str | None) -> list[str]:
    hits = PR_TITLE_ISSUE_RE.findall(pr.title)
    if pr_slug:
        hits = [*hits, *SLOT_CARD_RE.findall(pr_slug)]
    return sorted(
        {
            norm
            for hit in hits
            if (norm := normalize_issue_num(hit)) is not None and not index.is_closed(norm, pr.repo_name)
        }
    )


def _pr_row(index: _RowIndex, pr: PullRequestInfo) -> InFlightRow | None:
    if (pr.repo_name, pr.number) in index.used_prs:
        return None
    pr_slug = root_slug_of(pr.head_ref_name)
    if pr_slug and index.is_slug_completed_only(pr_slug, pr.repo_name):
        return None
    cand_issues = sorted(set(index.active_issues_for(pr_slug or "", pr.repo_name)))
    if not cand_issues:
        cand_issues = _pr_fallback_issues(index, pr, pr_slug)
    index.claim(pr.repo_name, cand_issues, pr)
    group_cards = index.group_cards(cand_issues, pr.repo_name)
    title = group_cards[0].title if group_cards else pr.title
    return InFlightRow(
        issue_nums=cand_issues,
        target=pr.repo_name,
        title=_truncate(title),
        stage=_derive_stage(None, None, True),
        pr_ci=_derive_pr_ci(pr),
        mergeable_now=pr.merge_ready,
        live_runner="idle",
        notes=_derive_notes(group_cards, None, pr, None),
        sort_bucket=2,
        total_time=format_duration(branch_started(pr.head_ref_name), index.now),
        source=f"PR #{pr.number}",
        slug=pr_slug or "",
        distinct=True,
        rank=_attempt_rank(None, None, pr),
    )


def _merged_pr_for_issue(index: _RowIndex, issue_num: str, target: str) -> PullRequestInfo | None:
    merged = sorted(
        (
            p
            for p in index.closed_prs
            if p.state == "MERGED" and p.repo_name == target and not _is_child_head(p.head_ref_name)
        ),
        key=lambda p: -p.number,
    )
    return _match_pr_for_unit(None, None, [issue_num], merged, repo_name=target)


def _card_row(index: _RowIndex, card: ProjectCard) -> InFlightRow | None:
    if not card.is_active or card.key in index.used_keys:
        return None
    merged_pr = _merged_pr_for_issue(index, card.issue_num, card.repo_name)
    if merged_pr is not None:
        return InFlightRow(
            issue_nums=[card.issue_num],
            target=card.repo_name,
            title=_truncate(card.title),
            stage=MERGED_STAGE,
            pr_ci=f"[#{merged_pr.number}]({merged_pr.url}) merged",
            live_runner="idle",
            notes="PR merged; run post-pr-merge",
            sort_bucket=3,
            source="project-card",
            distinct=True,
        )
    stage = "In review" if card.status == "in review" else "Not started"
    return InFlightRow(
        issue_nums=[card.issue_num],
        target=card.repo_name,
        title=_truncate(card.title),
        stage=stage,
        pr_ci="—",
        live_runner="idle",
        notes=_card_fallback_note(card),
        sort_bucket=3,
        source="project-card",
    )


def _issue_sort_value(num: str) -> int:
    return int(num) if num.isdigit() else 999999


def _sort_rows(rows: list[InFlightRow]) -> list[InFlightRow]:
    group_bucket: dict[tuple[str, str], int] = {}
    for r in rows:
        if r.issue_nums:
            key = (r.target, r.issue_nums[0])
            group_bucket[key] = min(group_bucket.get(key, r.sort_bucket), r.sort_bucket)

    def sort_key(r: InFlightRow) -> tuple[int, int, int, str, str]:
        first_issue = r.issue_nums[0] if r.issue_nums else ""
        bucket = group_bucket.get((r.target, first_issue), r.sort_bucket) if first_issue else r.sort_bucket
        return (bucket, _issue_sort_value(first_issue), r.sort_bucket, r.title, r.source)

    rows.sort(key=sort_key)
    return rows


def build_in_flight_rows(
    cards: list[ProjectCard],
    intents: list[IntentMapping],
    worktrees: list[WorktreeFlow],
    prs: list[PullRequestInfo],
    live_by_key: dict[str, LiveFlowTree],
    now: datetime | None = None,
    pr_state: Callable[[str, int], str | None] | None = None,
    closed_prs: list[PullRequestInfo] | None = None,
) -> list[InFlightRow]:
    wt_by_slug: dict[str, WorktreeFlow] = {w.slug: w for w in worktrees}
    for wt in worktrees:
        for alias in slug_aliases(wt.slug):
            wt_by_slug.setdefault(alias, wt)
    index = _RowIndex(
        cards=cards,
        prs=prs,
        closed_prs=closed_prs or [],
        live_by_key=live_by_key,
        wt_by_slug=wt_by_slug,
        now=now or datetime.now(UTC),
        pr_state=pr_state,
    )
    index.index_cards()
    index.index_intents(intents)
    candidates: list[InFlightRow | None] = [_worktree_row(index, wt) for wt in worktrees]
    candidates += [_live_row(index, live) for live in live_by_key.values()]
    candidates += [_pr_row(index, pr) for pr in prs]
    candidates += [_card_row(index, card) for card in cards]
    return _sort_rows(merge_rows_per_issue([row for row in candidates if row is not None]))


def merge_rows_per_issue(rows: list[InFlightRow]) -> list[InFlightRow]:
    kept: list[InFlightRow] = []
    for row in sorted(rows, key=lambda r: r.rank, reverse=True):
        host = next(
            (k for k in kept if row.issue_nums and k.target == row.target and set(k.issue_nums) & set(row.issue_nums)),
            None,
        )
        if host is None or row.distinct:
            kept.append(row)
            continue
        host.issue_nums = sorted(set(host.issue_nums) | set(row.issue_nums), key=_issue_sort_value)
        note = f"stale attempt {row.source} ({row.stage}; {row.live_runner})"
        host.notes = note if host.notes == "—" else f"{host.notes}; {note}"
    return kept
