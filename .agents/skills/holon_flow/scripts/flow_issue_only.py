from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import issue_ref
from flow_worktree import clean_slug

CHECKPOINT_GLOB = ".holon/flow/checkpoint-*.json"
CHECKPOINT_PREFIX = "checkpoint-"
CLOCK_SLACK_SECONDS = 2.0


def bare_issue_ref(issue: str) -> str:
    return issue.split("/", 1)[1] if "/" in issue else issue


def issue_number(issue: str) -> int:
    return issue_ref.split_issue_ref(bare_issue_ref(issue))[1]


def provisional_slug(issue: str) -> str:
    repo, number = issue_ref.split_issue_ref(bare_issue_ref(issue))
    return clean_slug(f"issue-{repo}-{number}")


def _checkpoint_work_item(data: dict[str, Any]) -> object:
    context = data.get("context")
    candidates = [
        context.get("intent_data") if isinstance(context, dict) else None,
        data.get("intent"),
        data,
    ]
    source = next((candidate for candidate in candidates if isinstance(candidate, dict)), data)
    return source.get("work_item")


def _checkpoint_slug(data: dict[str, Any], path: Path) -> str:
    named = data.get("intent_slug")
    if isinstance(named, str) and named.strip() and named != "unknown":
        return named
    return path.stem.removeprefix(CHECKPOINT_PREFIX)


def discovered_slug(target_worktree: Path, issue: str, started_at: float) -> str | None:
    number = issue_number(issue)
    resolved = target_worktree.resolve()
    roots = [resolved, *resolved.parent.glob("flow-*")]
    found: list[tuple[float, str]] = []
    for root in roots:
        for path in root.glob(CHECKPOINT_GLOB):
            try:
                modified = path.stat().st_mtime
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(data, dict) or modified < started_at - CLOCK_SLACK_SECONDS:
                continue
            if _checkpoint_work_item(data) == number:
                found.append((modified, _checkpoint_slug(data, path)))
    return max(found)[1] if found else None


def launch_clock() -> float:
    return time.time()
