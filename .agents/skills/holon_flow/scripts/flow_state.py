from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

from harness_shell import utc_stamp
from host_sleep import current_stage_and_step


def _git_branch(worktree: Path) -> str | None:
    if not (worktree / ".git").exists():
        return None
    try:
        res = subprocess.run(
            ["git", "-C", str(worktree), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    branch = res.stdout.strip()
    return branch if res.returncode == 0 and branch and branch != "HEAD" else None


def branch_matches_flow_slug(head_ref: str, slug: str) -> bool:
    if not head_ref or not slug:
        return False
    if re.search(rf"(?:^|/)I-\d+-{re.escape(slug)}(?:/|$)", head_ref):
        return True
    return head_ref == f"flow-{slug}" or head_ref == slug


def _query_open_prs(worktree: Path, head: str | None = None) -> list[dict[str, Any]]:
    cmd = ["gh", "pr", "list", "--state", "open", "--json", "number,headRefName,title,url", "--limit", "100"]
    if head:
        cmd.extend(["--head", head])
    try:
        res = subprocess.run(cmd, cwd=worktree, capture_output=True, text=True, check=False, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return []
    if res.returncode != 0 or not res.stdout.strip():
        return []
    try:
        data = json.loads(res.stdout)
    except ValueError:
        return []
    return [pr for pr in data if isinstance(pr, dict)] if isinstance(data, list) else []


def find_live_branch_pr(worktree: Path | None, slug: str) -> dict[str, Any] | None:
    if worktree is None or not worktree.is_dir():
        return None
    branch = _git_branch(worktree)
    if branch is None:
        return None
    if branch.startswith("I-"):
        by_head = _query_open_prs(worktree, head=branch)
        if by_head:
            return sorted(by_head, key=lambda pr: -int(pr.get("number") or 0))[0]
    prs = _query_open_prs(worktree)
    matching = [pr for pr in prs if branch_matches_flow_slug(str(pr.get("headRefName") or ""), slug)]
    if not matching:
        return None
    return sorted(matching, key=lambda pr: -int(pr.get("number") or 0))[0]


def _checkpoint_stages(worktree: Path | None, slug: str) -> list[str]:
    if worktree is None:
        return []
    with contextlib.suppress(OSError, ValueError):
        data = json.loads((worktree / f".holon/flow/checkpoint-{slug}.json").read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("completed_stages"), list):
            return [str(s) for s in data["completed_stages"]]
    return []


def build_running_state(
    slug: str,
    outcome: dict[str, Any],
    worktree: Path | None,
    agent: str,
    model: str,
    resuming: bool,
    pr: dict[str, Any] | None = None,
) -> dict[str, Any]:
    stages = _checkpoint_stages(worktree, slug)
    now_stamp = utc_stamp()
    start_time = str(outcome.setdefault("start_time", now_stamp))
    steps = outcome["step_log"].steps if outcome.get("step_log") else []
    current_stage, current_step = current_stage_and_step(steps, stages)
    state: dict[str, Any] = {
        "slug": slug,
        "status": "running",
        "exit_code": None,
        "pid": os.getpid(),
        "start_time": start_time,
        "heartbeat_at": now_stamp,
        "resuming": resuming,
        "pr_number": pr.get("number") if pr else None,
        "pr_url": pr.get("url") if pr else None,
        "stage_reached": stages[-1] if stages else None,
        "current_stage": current_stage,
        "current_step": current_step,
        "completed_stages": stages,
        "agent": agent,
        "model": model,
        "next_action": "monitor running flow",
        "log_path": str(outcome["log_path"]) if outcome.get("log_path") else None,
        "worktree": str(worktree) if worktree else None,
        "intent_path": str(outcome["intent"]) if outcome.get("intent") else None,
        "steps": steps,
    }
    if outcome.get("battery_warning"):
        state["battery_warning"] = outcome["battery_warning"]
    return state


def write_running_state(
    slug: str,
    outcome: dict[str, Any],
    worktree: Path | None,
    agent: str,
    model: str,
    resuming: bool,
    state_dir: Path,
    pr_finder: Callable[[Path | None, str], dict[str, Any] | None] = find_live_branch_pr,
) -> Path:
    pr = pr_finder(worktree, slug)
    if pr is not None:
        outcome["live_pr"] = pr
    state_dir.mkdir(parents=True, exist_ok=True)
    path = state_dir / f"flow_{slug}_state.json"
    payload = build_running_state(slug, outcome, worktree, agent, model, resuming, pr=pr)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path
