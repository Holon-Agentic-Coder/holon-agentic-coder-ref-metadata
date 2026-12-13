from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from bean_progress_beans import _infer_target_from_bean
from bean_progress_cells import (
    _attempt_rank,
    _derive_agent_model,
    _derive_last_activity,
    _derive_live_runner,
    _derive_notes,
    _derive_pr_ci,
)
from bean_progress_models import (
    MERGED_STAGE,
    BeanRecord,
    InFlightRow,
    IntentMapping,
    LiveFlowTree,
    PullRequestInfo,
    WorktreeFlow,
)
from bean_progress_pr_match import (
    _active_child_position,
    _final_pr,
    _is_child_head,
    _match_pr_for_unit,
    _merged_children,
)
from bean_progress_row_index import (
    _final_pr_cells,
    _live_bucket,
    _RowIndex,
    _worktree_blockers,
    _worktree_candidate_beans,
    _worktree_pr,
    _worktree_stage_cells,
    _worktree_title,
)
from bean_progress_stages import _derive_stage
from bean_progress_timing import _truncate, branch_started, format_duration, root_slug_of, slug_aliases


def _worktree_row(index: _RowIndex, wt: WorktreeFlow) -> InFlightRow | None:
    cand_beans = _worktree_candidate_beans(index, wt)
    if cand_beans is None:
        return None
    split = _active_child_position(wt)
    pr = _worktree_pr(index, wt, split, cand_beans)
    live = index.resolve_live(wt)
    final = None if pr else _final_pr(wt, index.closed_prs)
    merged_kids = _merged_children(wt, index.closed_prs) if split else []
    group_beans = index.group_beans(cand_beans)
    index.claim(cand_beans, pr)
    index.used_worktrees.add(str(wt.path))
    blockers = _worktree_blockers(index, wt)
    stage_cells = _worktree_stage_cells(wt, live, pr, split, blockers, group_beans, merged_kids)
    cells = _final_pr_cells(stage_cells, final, live)
    agent, model = _derive_agent_model(wt, live)
    return InFlightRow(
        bean_nums=cand_beans,
        target=wt.repo_name,
        title=_truncate(_worktree_title(wt, group_beans)),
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


def _live_target(pr: PullRequestInfo | None, group_beans: list[BeanRecord]) -> str:
    if pr:
        return pr.repo_name
    return _infer_target_from_bean(group_beans[0]) if group_beans else "HAC"


def _live_row(index: _RowIndex, live: LiveFlowTree) -> InFlightRow | None:
    if _live_already_covered(index, live):
        return None
    nums = live.bean_nums + index.active_beans_for(live.slug or "")
    cand_beans = sorted({n for n in nums if not index.is_closed(n)})
    if live.bean_nums and not cand_beans:
        return None
    unclaimed = [p for p in index.prs if (p.repo_name, p.number) not in index.used_prs]
    pr = _match_pr_for_unit(None, live.slug, cand_beans, unclaimed)
    index.claim(cand_beans, pr)
    group_beans = index.group_beans(cand_beans)
    title = group_beans[0].title if group_beans else (live.slug or "active flow")
    agent, model = _derive_agent_model(None, live)
    return InFlightRow(
        bean_nums=cand_beans,
        target=_live_target(pr, group_beans),
        title=_truncate(title),
        stage=_derive_stage(None, live, pr is not None),
        pr_ci=_derive_pr_ci(pr),
        mergeable_now=bool(pr and pr.merge_ready),
        live_runner=_derive_live_runner(None, live),
        live=live.kind == "running",
        notes=_derive_notes(group_beans, None, pr, live),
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


def _pr_row(index: _RowIndex, pr: PullRequestInfo) -> InFlightRow | None:
    if (pr.repo_name, pr.number) in index.used_prs:
        return None
    pr_slug = root_slug_of(pr.head_ref_name)
    if pr_slug and index.is_slug_completed_only(pr_slug):
        return None
    cand_beans = sorted(set(index.active_beans_for(pr_slug or "")))
    index.used_beans.update(cand_beans)
    group_beans = index.group_beans(cand_beans)
    title = group_beans[0].title if group_beans else pr.title
    return InFlightRow(
        bean_nums=cand_beans,
        target=pr.repo_name,
        title=_truncate(title),
        stage=_derive_stage(None, None, True),
        pr_ci=_derive_pr_ci(pr),
        mergeable_now=pr.merge_ready,
        live_runner="idle",
        notes=_derive_notes(group_beans, None, pr, None),
        sort_bucket=2,
        total_time=format_duration(branch_started(pr.head_ref_name), index.now),
        source=f"PR #{pr.number}",
        slug=pr_slug or "",
        distinct=True,
        rank=_attempt_rank(None, None, pr),
    )


def _merged_pr_for_bean(index: _RowIndex, bnum: str, target: str) -> PullRequestInfo | None:
    merged = sorted(
        (
            p
            for p in index.closed_prs
            if p.state == "MERGED" and p.repo_name == target and not _is_child_head(p.head_ref_name)
        ),
        key=lambda p: -p.number,
    )
    return _match_pr_for_unit(None, None, [bnum], merged)


def _bean_row(index: _RowIndex, bnum: str, bean: BeanRecord) -> InFlightRow | None:
    if bnum in index.used_beans or bean.status != "in-progress":
        return None
    target = _infer_target_from_bean(bean)
    merged_pr = _merged_pr_for_bean(index, bnum, target)
    if merged_pr is not None:
        return InFlightRow(
            bean_nums=[bnum],
            target=target,
            title=_truncate(bean.title),
            stage=MERGED_STAGE,
            pr_ci=f"[#{merged_pr.number}]({merged_pr.url}) merged",
            live_runner="idle",
            notes="PR merged; run post-pr-merge",
            sort_bucket=3,
            source="bean",
            distinct=True,
        )
    return InFlightRow(
        bean_nums=[bnum],
        target=target,
        title=_truncate(bean.title),
        stage="Not started",
        pr_ci="—",
        live_runner="idle",
        notes=_derive_notes([bean], None, None, None),
        sort_bucket=3,
        source="bean",
    )


def _sort_rows(rows: list[InFlightRow]) -> list[InFlightRow]:
    group_bucket: dict[str, int] = {}
    for r in rows:
        if r.bean_nums:
            group_bucket[r.bean_nums[0]] = min(group_bucket.get(r.bean_nums[0], r.sort_bucket), r.sort_bucket)

    def sort_key(r: InFlightRow) -> tuple[int, str, int, str, str]:
        first_bean = r.bean_nums[0] if r.bean_nums else "9999"
        return (group_bucket.get(first_bean, r.sort_bucket), first_bean, r.sort_bucket, r.title, r.source)

    rows.sort(key=sort_key)
    return rows


def build_in_flight_rows(
    beans: dict[str, BeanRecord],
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
        beans=beans,
        prs=prs,
        closed_prs=closed_prs or [],
        live_by_key=live_by_key,
        wt_by_slug=wt_by_slug,
        now=now or datetime.now(UTC),
        pr_state=pr_state,
    )
    index.index_intents(intents)
    candidates: list[InFlightRow | None] = [_worktree_row(index, wt) for wt in worktrees]
    candidates += [_live_row(index, live) for live in live_by_key.values()]
    candidates += [_pr_row(index, pr) for pr in prs]
    candidates += [_bean_row(index, bnum, bean) for bnum, bean in sorted(beans.items())]
    return _sort_rows(merge_rows_per_bean([row for row in candidates if row is not None]))


def merge_rows_per_bean(rows: list[InFlightRow]) -> list[InFlightRow]:
    kept: list[InFlightRow] = []
    for row in sorted(rows, key=lambda r: r.rank, reverse=True):
        host = next((k for k in kept if row.bean_nums and set(k.bean_nums) & set(row.bean_nums)), None)
        if host is None or row.distinct:
            kept.append(row)
            continue
        host.bean_nums = sorted(set(host.bean_nums) | set(row.bean_nums))
        note = f"stale attempt {row.source} ({row.stage}; {row.live_runner})"
        host.notes = note if host.notes == "—" else f"{host.notes}; {note}"
    return kept
