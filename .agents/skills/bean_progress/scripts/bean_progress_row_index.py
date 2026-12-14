from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from bean_progress_cells import _derive_notes, _derive_pr_ci, _prefix_note
from bean_progress_models import (
    CLOSED_STAGE,
    EXCLUDED_STATUSES,
    MERGED_STAGE,
    VERSION_SUFFIX_RE,
    BeanRecord,
    Blocker,
    IntentMapping,
    LiveFlowTree,
    PullRequestInfo,
    WorktreeFlow,
)
from bean_progress_pr_match import _match_pr_for_unit, _split_prs, _split_stage
from bean_progress_stages import _compact_stage, _derive_stage, resolve_blockers
from bean_progress_timing import slug_aliases


def _slug_lookup(index: dict[str, list[str]], slug: str) -> list[str]:
    for cand in slug_aliases(slug):
        if cand in index:
            return index[cand]
    for cand in slug_aliases(slug):
        stripped = VERSION_SUFFIX_RE.sub("", cand)
        if stripped in index:
            return index[stripped]
    return []


@dataclass
class _RowIndex:
    beans: dict[str, BeanRecord]
    prs: list[PullRequestInfo]
    closed_prs: list[PullRequestInfo]
    live_by_key: dict[str, LiveFlowTree]
    wt_by_slug: dict[str, WorktreeFlow]
    now: datetime
    pr_state: Callable[[str, int], str | None] | None
    active_by_slug: dict[str, list[str]] = field(default_factory=dict)
    all_by_slug: dict[str, list[str]] = field(default_factory=dict)
    used_beans: set[str] = field(default_factory=set)
    used_worktrees: set[str] = field(default_factory=set)
    used_prs: set[tuple[str, int]] = field(default_factory=set)

    def is_closed(self, num: str) -> bool:
        return num in self.beans and self.beans[num].status in EXCLUDED_STATUSES

    def index_intents(self, intents: list[IntentMapping]) -> None:
        for intent in intents:
            active_nums = [n for n in intent.bean_nums if not self.is_closed(n)]
            for key in {intent.slug, intent.file_slug} - {""}:
                self.all_by_slug.setdefault(key, []).extend(intent.bean_nums)
                if active_nums:
                    self.active_by_slug.setdefault(key, []).extend(active_nums)
        for intent in intents:
            active_nums = [n for n in intent.bean_nums if not self.is_closed(n)]
            aliases = {alias for raw in (intent.slug, intent.file_slug) if raw for alias in slug_aliases(raw)}
            for alias in aliases:
                if alias not in self.all_by_slug:
                    self.all_by_slug[alias] = list(intent.bean_nums)
                    if active_nums:
                        self.active_by_slug[alias] = list(active_nums)

    def active_beans_for(self, slug: str) -> list[str]:
        return list(_slug_lookup(self.active_by_slug, slug))

    def is_slug_completed_only(self, slug: str) -> bool:
        nums = _slug_lookup(self.all_by_slug, slug)
        return bool(nums) and all(self.is_closed(n) for n in nums)

    def beans_for_slug(self, slug: str) -> list[str]:
        return list(_slug_lookup(self.active_by_slug, slug) or _slug_lookup(self.all_by_slug, slug))

    def group_beans(self, nums: list[str]) -> list[BeanRecord]:
        return [self.beans[n] for n in nums if n in self.beans]

    def resolve_live(self, wt: WorktreeFlow) -> LiveFlowTree | None:
        if str(wt.path) in self.live_by_key:
            return self.live_by_key[str(wt.path)]
        for alias in slug_aliases(wt.slug):
            if (found := self.live_by_key.get(f"slug:{alias}")) is not None:
                return found
        return None

    def claim(self, cand_beans: list[str], pr: PullRequestInfo | None) -> None:
        if pr:
            self.used_prs.add((pr.repo_name, pr.number))
        self.used_beans.update(cand_beans)


@dataclass
class _StageCells:
    stage: str
    stage_compact: str
    pr_ci: str
    notes: str
    stale: bool = False


def _worktree_candidate_beans(index: _RowIndex, wt: WorktreeFlow) -> list[str] | None:
    cand_beans = index.active_beans_for(wt.slug)
    for emb in wt.embedded_bean_nums:
        if emb not in cand_beans and not index.is_closed(emb):
            cand_beans.append(emb)
    all_embedded_done = bool(wt.embedded_bean_nums) and all(index.is_closed(n) for n in wt.embedded_bean_nums)
    if index.is_slug_completed_only(wt.slug) or (not cand_beans and all_embedded_done):
        return None
    return sorted(set(cand_beans))


def _worktree_pr(
    index: _RowIndex, wt: WorktreeFlow, split: tuple[int, str, int | None] | None, cand_beans: list[str]
) -> PullRequestInfo | None:
    if not split:
        return _match_pr_for_unit(wt, wt.slug, cand_beans, index.prs)
    pr, flow_prs = _split_prs(wt, split, index.prs)
    index.used_prs.update((p.repo_name, p.number) for p in flow_prs)
    return pr or _match_pr_for_unit(wt, wt.slug, cand_beans, index.prs)


def _worktree_blockers(index: _RowIndex, wt: WorktreeFlow) -> list[Blocker]:
    if wt.admission.get("state") != "blocked":
        return []
    return resolve_blockers(
        wt.admission, wt.repo_name, prs=index.prs, bean_for_slug=index.beans_for_slug, pr_state=index.pr_state
    )


def _worktree_stage_cells(
    wt: WorktreeFlow,
    live: LiveFlowTree | None,
    pr: PullRequestInfo | None,
    split: tuple[int, str, int | None] | None,
    blockers: list[Blocker],
    group_beans: list[BeanRecord],
    merged_kids: list[int],
) -> _StageCells:
    stage = _derive_stage(wt, live, pr is not None, blockers)
    is_blocked = stage.startswith("Stage 3 (Blocked")
    stage_compact = _compact_stage(stage, blockers, live) if is_blocked else stage
    if split and stage.startswith("Stage") and not is_blocked:
        stage = stage_compact = _split_stage(stage, split)
    notes = _derive_notes(group_beans, wt, pr, live)
    if stage_compact != stage:
        notes = _prefix_note("Blocked by " + ", ".join(b.name for b in blockers), notes)
    return _StageCells(stage, stage_compact, _derive_pr_ci(pr, merged_kids), notes)


def _final_pr_cells(cells: _StageCells, final: PullRequestInfo | None, live: LiveFlowTree | None) -> _StageCells:
    if final is not None and final.state == "MERGED":
        notes = _prefix_note("PR merged; run post-pr-merge", cells.notes)
        return _StageCells(MERGED_STAGE, MERGED_STAGE, f"[#{final.number}]({final.url}) merged", notes, True)
    if final is not None and final.state == "CLOSED" and live is None:
        notes = _prefix_note("PR closed, runner dead; clean-workspace", cells.notes)
        return _StageCells(CLOSED_STAGE, CLOSED_STAGE, f"[#{final.number}]({final.url}) closed", notes, True)
    return cells


def _worktree_title(wt: WorktreeFlow, group_beans: list[BeanRecord]) -> str:
    if group_beans:
        return " + ".join(b.title for b in group_beans)
    return wt.slug.replace("-", " ")


def _live_bucket(live: LiveFlowTree | None) -> int:
    if live is None:
        return 2
    return 0 if live.kind == "running" else 1
