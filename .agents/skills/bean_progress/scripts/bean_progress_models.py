from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

EXCLUDED_STATUSES = frozenset({"completed", "scrapped"})


BEAN_FILE_RE = re.compile(r"^holon-agentic-coder-ref-metadata-(\d{4})--(.+)\.md$")


INTENT_FILE_RE = re.compile(r"^intent-((?:\d{4}-)+)(.+)\.json$")


WORKTREE_BEAN_RE = re.compile(r"(?:^|-)(?:bean|intent)-(\d{4})(?:-|$)")


BRANCH_SLUG_RE = re.compile(r"^I-\d+-([^/]+)/")


BRANCH_TS_RE = re.compile(r"^I-(\d+)-")


CHILD_RE = re.compile(r"/P-[^/]*?--(\d+)-([^/]+)")


MERGED_STAGE = "Merged — post-merge pending"


CLOSED_STAGE = "PR closed — dead worktree"


VERSION_SUFFIX_RE = re.compile(r"-v\d+$")


STAGE_ORDER = ["intent", "plan", "execute", "review", "calibrate", "completed"]


LEDGER_REL = Path("holon-knowledge") / "ledger" / "intents.jsonl"


APPROVAL_MARKER = "Ensemble Consensus Review — APPROVED"


BOOKKEEPING_PREFIXES = ("plans/", "executions/", "holon-knowledge/")


PR_FILES_LIMIT = 100


CALIBRATION_RE = re.compile(r"(?:^|/)plans/.+_calibration\.md$")


GITHUB_REMOTE_RE = re.compile(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$")


STAGE_LABELS = {
    "intent": "Stage 1 (Intent)",
    "plan": "Stage 2 (Plan)",
    "execute": "Stage 3 (Execute)",
    "review": "Stage 4 (Review)",
    "calibrate": "Stage 5 (Calibrate)",
}


@dataclass
class BeanRecord:
    bean_num: str
    slug: str
    title: str
    status: str
    priority: str
    bean_type: str
    tags: list[str]
    blocked_by: list[str]
    path: Path


@dataclass
class IntentMapping:
    path: Path
    slug: str
    bean_nums: list[str]
    file_slug: str = ""


@dataclass
class RepoTarget:
    name: str
    root: Path
    multi_worktree: bool
    github_repo: str | None = None


@dataclass
class WorktreeFlow:
    repo_name: str
    path: Path
    dir_name: str
    slug: str
    current_stage: str | None
    completed_stages: list[str]
    timestamp: str | None
    agent: str | None
    model: str | None
    execution_branch: str | None
    plan_branch: str | None
    intent_branch: str | None
    review_iterations_done: int
    admission: dict[str, Any]
    stage_results: dict[str, Any]
    dirty_count: int = 0
    has_calibration_file: bool = False
    checkpoint_path: Path | None = None
    embedded_bean_nums: list[str] = field(default_factory=list)
    stage_started: datetime | None = None
    flow_started: datetime | None = None
    checkpoint_time: datetime | None = None
    last_log: str = ""
    last_commit_time: datetime | None = None
    last_commit_subject: str = ""
    children: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class PullRequestInfo:
    repo_name: str
    number: int
    title: str
    url: str
    head_ref_name: str
    mergeable: str
    is_draft: bool
    reviews_count: int
    comments_count: int
    ci_summary: str
    state: str = "OPEN"
    merge_ready: bool = False


@dataclass
class ProcessInfo:
    pid: int
    ppid: int
    etime: str
    stat: str
    command: str


@dataclass
class LiveFlowTree:
    root_pid: int
    etime: str
    kind: str
    session_owner: str
    worktree_path: str | None
    slug: str | None
    bean_nums: list[str]
    agent: str | None
    model: str | None
    docker_role: str | None
    docker_resolve: bool
    docker_iteration: int | None
    duplicate_trees: int = 1


@dataclass
class Blocker:
    kind: str
    pr: int | None
    bean: str | None
    slug: str | None
    files: list[str]
    gone: bool
    name: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "pr": self.pr,
            "bean": self.bean,
            "slug": self.slug,
            "files": self.files,
            "gone": self.gone,
        }


@dataclass
class InFlightRow:
    bean_nums: list[str]
    target: str
    title: str
    stage: str
    pr_ci: str
    live_runner: str
    notes: str
    sort_bucket: int
    live: bool = False
    time_in_stage: str = "—"
    total_time: str = "—"
    source: str = ""
    rank: tuple[float, ...] = ()
    agent: str = "—"
    model: str = "—"
    last_activity: str = "—"
    stage_compact: str = ""
    blockers: list[Blocker] = field(default_factory=list)
    slug: str = ""
    distinct: bool = False
    mergeable_now: bool = False

    @property
    def merge_state(self) -> str:
        if self.stage == MERGED_STAGE:
            return "merged"
        return "ready" if self.mergeable_now else "not-ready"

    def notes_cell(self) -> str:
        parts = [p for p in (self.live_runner, self.notes if self.notes != "—" else "") if p]
        return "; ".join(parts) if parts else "—"

    def as_dict(self) -> dict[str, Any]:
        return {
            "bean_nums": self.bean_nums,
            "target": self.target,
            "title": self.title,
            "agent": self.agent,
            "model": self.model,
            "stage": self.stage,
            "time_in_stage": self.time_in_stage,
            "pr_ci": self.pr_ci,
            "mergeable_now": self.mergeable_now,
            "merge_state": self.merge_state,
            "total_time": self.total_time,
            "last_activity": self.last_activity,
            "live": self.live,
            "live_runner": self.live_runner,
            "notes": self.notes_cell(),
            "blocked_by": [b.as_dict() for b in self.blockers],
            "flow": self.slug,
        }
