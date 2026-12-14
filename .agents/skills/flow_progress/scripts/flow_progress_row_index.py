from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from flow_progress_cells import _derive_notes, _derive_pr_ci, _prefix_note
from flow_progress_models import (
    CLOSED_STAGE,
    MERGED_STAGE,
    VERSION_SUFFIX_RE,
    Blocker,
    IntentMapping,
    LiveFlowTree,
    ProjectCard,
    PullRequestInfo,
    WorktreeFlow,
)
from flow_progress_pr_match import _match_pr_for_unit, _split_prs, _split_stage
from flow_progress_stages import _compact_stage, _derive_stage, resolve_blockers
from flow_progress_timing import slug_aliases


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
    cards: list[ProjectCard]
    prs: list[PullRequestInfo]
    closed_prs: list[PullRequestInfo]
    live_by_key: dict[str, LiveFlowTree]
    wt_by_slug: dict[str, WorktreeFlow]
    now: datetime
    pr_state: Callable[[str, int], str | None] | None
    cards_by_key: dict[tuple[str, str], ProjectCard] = field(default_factory=dict)
    cards_by_issue: dict[str, list[ProjectCard]] = field(default_factory=dict)
    closed_keys: set[tuple[str, str]] = field(default_factory=set)
    active_by_slug: dict[str, list[str]] = field(default_factory=dict)
    all_by_slug: dict[str, list[str]] = field(default_factory=dict)
    used_keys: set[tuple[str, str]] = field(default_factory=set)
    used_worktrees: set[str] = field(default_factory=set)
    used_prs: set[tuple[str, int]] = field(default_factory=set)

    def index_cards(self) -> None:
        for card in self.cards:
            self.cards_by_key[card.key] = card
            self.cards_by_issue.setdefault(card.issue_num, []).append(card)
            if card.is_closed:
                self.closed_keys.add(card.key)

    def is_closed(self, num: str, repo_name: str | None = None) -> bool:
        if repo_name:
            return (repo_name, num) in self.closed_keys
        matching = self.cards_by_issue.get(num, [])
        return bool(matching) and all(c.is_closed for c in matching)

    def _record_intent_key(self, key: str, all_nums: list[str], active_nums: list[str], *, overwrite: bool) -> None:
        if overwrite:
            self.all_by_slug.setdefault(key, []).extend(all_nums)
            if active_nums:
                self.active_by_slug.setdefault(key, []).extend(active_nums)
            return
        if key not in self.all_by_slug:
            self.all_by_slug[key] = list(all_nums)
            if active_nums:
                self.active_by_slug[key] = list(active_nums)

    def index_intents(self, intents: list[IntentMapping]) -> None:
        for intent in intents:
            active_nums = [n for n in intent.issue_nums if not self.is_closed(n, intent.repo_name or None)]
            for key in {intent.slug, intent.file_slug} - {""}:
                self._record_intent_key(key, intent.issue_nums, active_nums, overwrite=True)
        for intent in intents:
            active_nums = [n for n in intent.issue_nums if not self.is_closed(n, intent.repo_name or None)]
            aliases = {alias for raw in (intent.slug, intent.file_slug) if raw for alias in slug_aliases(raw)}
            for alias in aliases:
                self._record_intent_key(alias, intent.issue_nums, active_nums, overwrite=False)

    def active_issues_for(self, slug: str, repo_name: str | None = None) -> list[str]:
        nums = _slug_lookup(self.active_by_slug, slug)
        if not repo_name:
            return list(nums)
        return [n for n in nums if not self.is_closed(n, repo_name)]

    def is_slug_completed_only(self, slug: str, repo_name: str | None = None) -> bool:
        nums = _slug_lookup(self.all_by_slug, slug)
        return bool(nums) and all(self.is_closed(n, repo_name) for n in nums)

    def issues_for_slug(self, slug: str) -> list[str]:
        return list(_slug_lookup(self.active_by_slug, slug) or _slug_lookup(self.all_by_slug, slug))

    def group_cards(self, nums: list[str], repo_name: str | None = None) -> list[ProjectCard]:
        found: list[ProjectCard] = []
        for num in nums:
            if repo_name and (card := self.cards_by_key.get((repo_name, num))) is not None:
                found.append(card)
                continue
            matches = self.cards_by_issue.get(num, [])
            if len(matches) == 1:
                found.append(matches[0])
        return found

    def resolve_live(self, wt: WorktreeFlow) -> LiveFlowTree | None:
        if str(wt.path) in self.live_by_key:
            return self.live_by_key[str(wt.path)]
        for alias in slug_aliases(wt.slug):
            if (found := self.live_by_key.get(f"slug:{alias}")) is not None:
                return found
        return None

    def claim(self, repo_name: str, cand_issues: list[str], pr: PullRequestInfo | None) -> None:
        if pr:
            self.used_prs.add((pr.repo_name, pr.number))
        target = pr.repo_name if pr else repo_name
        for num in cand_issues:
            self.used_keys.add((target, num))


@dataclass
class _StageCells:
    stage: str
    stage_compact: str
    pr_ci: str
    notes: str
    stale: bool = False


def _worktree_candidate_issues(index: _RowIndex, wt: WorktreeFlow) -> list[str] | None:
    cand_issues = index.active_issues_for(wt.slug, wt.repo_name)
    for emb in wt.embedded_issue_nums:
        if emb not in cand_issues and not index.is_closed(emb, wt.repo_name):
            cand_issues.append(emb)
    all_embedded_done = bool(wt.embedded_issue_nums) and all(
        index.is_closed(n, wt.repo_name) for n in wt.embedded_issue_nums
    )
    if index.is_slug_completed_only(wt.slug, wt.repo_name) or (not cand_issues and all_embedded_done):
        return None
    return sorted(set(cand_issues))


def _worktree_pr(
    index: _RowIndex, wt: WorktreeFlow, split: tuple[int, str, int | None] | None, cand_issues: list[str]
) -> PullRequestInfo | None:
    if not split:
        return _match_pr_for_unit(wt, wt.slug, cand_issues, index.prs, repo_name=wt.repo_name)
    pr, flow_prs = _split_prs(wt, split, index.prs)
    index.used_prs.update((p.repo_name, p.number) for p in flow_prs)
    return pr or _match_pr_for_unit(wt, wt.slug, cand_issues, index.prs, repo_name=wt.repo_name)


def _worktree_blockers(index: _RowIndex, wt: WorktreeFlow) -> list[Blocker]:
    if wt.admission.get("state") != "blocked":
        return []
    return resolve_blockers(
        wt.admission, wt.repo_name, prs=index.prs, issue_for_slug=index.issues_for_slug, pr_state=index.pr_state
    )


def _worktree_stage_cells(
    wt: WorktreeFlow,
    live: LiveFlowTree | None,
    pr: PullRequestInfo | None,
    split: tuple[int, str, int | None] | None,
    blockers: list[Blocker],
    group_cards: list[ProjectCard],
    merged_kids: list[int],
) -> _StageCells:
    stage = _derive_stage(wt, live, pr is not None, blockers)
    is_blocked = stage.startswith("Stage 3 (Blocked")
    stage_compact = _compact_stage(stage, blockers, live) if is_blocked else stage
    if split and stage.startswith("Stage") and not is_blocked:
        stage = stage_compact = _split_stage(stage, split)
    notes = _derive_notes(group_cards, wt, pr, live)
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


def _worktree_title(wt: WorktreeFlow, group_cards: list[ProjectCard]) -> str:
    if group_cards:
        return " + ".join(c.title for c in group_cards)
    if wt.intent_title:
        return wt.intent_title
    return wt.slug.replace("-", " ")


def _live_bucket(live: LiveFlowTree | None) -> int:
    if live is None:
        return 2
    return 0 if live.kind == "running" else 1
