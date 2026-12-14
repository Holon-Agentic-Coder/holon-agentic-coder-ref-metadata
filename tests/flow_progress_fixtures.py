from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import flow_progress

NOW = datetime(2026, 11, 23, 12, 0, 0, tzinfo=UTC)


def _card(
    issue_num: str,
    *,
    repo_name: str = "HAC",
    title: str = "",
    status: str = "in progress",
    host: str = "",
    is_archived: bool = False,
) -> flow_progress.ProjectCard:
    return flow_progress.ProjectCard(
        issue_num=issue_num,
        repo_name=repo_name,
        title=title or f"Issue {issue_num}",
        status=status,
        host=host,
        is_archived=is_archived,
    )


def _wt(tmp_path: Path, name: str, slug: str, **kw: Any) -> flow_progress.WorktreeFlow:
    base: dict[str, Any] = {
        "repo_name": "HAC",
        "path": tmp_path / name,
        "dir_name": name,
        "slug": slug,
        "current_stage": "execute",
        "completed_stages": ["intent", "plan"],
        "timestamp": None,
        "agent": "claude-agent",
        "model": "claude-opus-5-5",
        "execution_branch": None,
        "plan_branch": None,
        "intent_branch": None,
        "review_iterations_done": 0,
        "admission": {},
        "stage_results": {},
    }
    base.update(kw)
    return flow_progress.WorktreeFlow(**base)


def _pr(number: int, head: str, title: str = "t", repo_name: str = "HAC") -> flow_progress.PullRequestInfo:
    return flow_progress.PullRequestInfo(
        repo_name, number, title, f"u/{number}", head, "MERGEABLE", False, 0, 0, "1/1 pass"
    )
