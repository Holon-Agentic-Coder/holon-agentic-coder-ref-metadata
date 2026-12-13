from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import bean_progress

NOW = datetime(2026, 11, 23, 12, 0, 0, tzinfo=UTC)


def _make_bean(beans_dir: Path, num: str, slug: str, frontmatter: str) -> Path:
    path = beans_dir / f"holon-agentic-coder-ref-metadata-{num}--{slug}.md"
    path.write_text(
        f"---\n# holon-agentic-coder-ref-metadata-{num}\n{frontmatter}\n---\n\n## Action\n", encoding="utf-8"
    )
    return path


def _wt(tmp_path: Path, name: str, slug: str, **kw: Any) -> bean_progress.WorktreeFlow:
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
    return bean_progress.WorktreeFlow(**base)


def _pr(number: int, head: str, title: str = "t") -> bean_progress.PullRequestInfo:
    return bean_progress.PullRequestInfo(
        "HAC", number, title, f"u/{number}", head, "MERGEABLE", False, 0, 0, "1/1 pass"
    )
