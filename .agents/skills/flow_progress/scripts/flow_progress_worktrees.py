from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from flow_progress_models import (
    GITHUB_REMOTE_RE,
    GOAL_ISSUE_RE,
    LEDGER_REL,
    SLOT_CARD_RE,
    WORKTREE_ISSUE_RE,
    RepoTarget,
    WorktreeFlow,
)
from flow_progress_project import normalize_issue_num
from flow_progress_timing import (
    branch_started,
    derive_stage_started,
    earliest_of,
    ledger_first_created,
    parse_iso,
    root_slug_of,
)


def _read_github_repo(git_dir: Path) -> str | None:
    if not git_dir.exists():
        return None
    try:
        proc = subprocess.run(
            ["git", "-C", str(git_dir), "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    match = GITHUB_REMOTE_RE.search(proc.stdout.strip())
    return match.group(1) if match else None


def discover_repos(repo_root: Path) -> list[RepoTarget]:
    candidates = [
        ("HAC", repo_root / "apps" / "holon-agentic-coder", True),
        ("Coherence", repo_root / "apps" / "holon-coherence", True),
        ("dev-env", repo_root.parent / "dev-env", True),
        ("harness", repo_root, False),
    ]
    repos: list[RepoTarget] = []
    for name, root, multi in candidates:
        if not root.is_dir():
            continue
        remote_probe = (root / "main") if (multi and (root / "main").is_dir()) else root
        if multi and not remote_probe.exists() and (root / ".git").exists():
            remote_probe = root / ".git"
        repos.append(
            RepoTarget(
                name=name,
                root=root,
                multi_worktree=multi,
                github_repo=_read_github_repo(remote_probe),
            )
        )
    return repos


def _git_dirty_count(worktree_dir: Path) -> int:
    try:
        proc = subprocess.run(
            ["git", "-C", str(worktree_dir), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return 0
    if proc.returncode != 0:
        return 0
    return sum(1 for line in proc.stdout.splitlines() if line.strip())


def _git_last_commit(worktree_dir: Path) -> tuple[datetime | None, str]:
    try:
        res = subprocess.run(
            ["git", "-C", str(worktree_dir), "log", "-1", "--format=%ct%x09%s"],
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None, ""
    stamp, _, subject = res.stdout.strip().partition("\t")
    if res.returncode != 0 or not stamp.isdigit():
        return None, ""
    return datetime.fromtimestamp(int(stamp), tz=UTC), subject.strip()


def _last_checkpoint_log(ctx: dict[str, Any]) -> str:
    logs = ctx.get("logs")
    if not isinstance(logs, list) or not logs:
        return ""
    return re.sub(r"^\[[^\]]*\]\s*", "", str(logs[-1]).strip())


def _first_nested_dict_list(obj: Any, key: str, depth: int = 0) -> list[dict[str, Any]]:
    if depth > 8 or not isinstance(obj, dict):
        return []
    val = obj.get(key)
    if isinstance(val, list) and val and all(isinstance(x, dict) for x in val):
        return val
    for sub in obj.values():
        found = _first_nested_dict_list(sub, key, depth + 1)
        if found:
            return found
    return []


def _load_children(checkpoints: list[Path]) -> list[dict[str, Any]]:
    best: list[dict[str, Any]] = []
    for path in checkpoints:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        raw = _first_nested_dict_list(data, "children_progress") or _first_nested_dict_list(data, "children")
        children: list[dict[str, Any]] = []
        for item in raw:
            idx = item.get("index")
            if not isinstance(idx, int) or isinstance(idx, bool):
                continue
            pr_no = item.get("pr_number")
            children.append(
                {
                    "index": idx,
                    "slug": str(item.get("slug") or ""),
                    "pr_number": pr_no if isinstance(pr_no, int) and not isinstance(pr_no, bool) else None,
                    "merged": item.get("merged") is True or str(item.get("status") or "").lower() == "merged",
                }
            )
        if len(children) > len(best):
            best = children
    return best


def _flow_checkpoints(entry: Path) -> list[Path]:
    flow_dir = entry / ".holon" / "flow"
    if not flow_dir.is_dir():
        return []
    return sorted(flow_dir.glob("checkpoint-*.json"), key=lambda p: p.stat().st_mtime, reverse=True)


def _read_checkpoint(ckpt_path: Path | None) -> dict[str, Any]:
    if ckpt_path is None:
        return {}
    try:
        loaded = json.loads(ckpt_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _dict_field(obj: dict[str, Any], key: str) -> dict[str, Any]:
    value = obj.get(key)
    return value if isinstance(value, dict) else {}


def _checkpoint_admission(data: dict[str, Any], ctx: dict[str, Any]) -> dict[str, Any]:
    admission = data.get("admission") if isinstance(data.get("admission"), dict) else ctx.get("admission")
    return admission if isinstance(admission, dict) else {}


def _checkpoint_slug(data: dict[str, Any], ctx: dict[str, Any], dir_name: str) -> str:
    return str(data.get("intent_slug") or (ctx.get("intent_data") or {}).get("slug") or dir_name.removeprefix("flow-"))


def _has_calibration_file(entry: Path, slug: str) -> bool:
    plans = entry / "plans"
    return plans.is_dir() and bool(list(plans.glob(f"I-*-{slug}/*_calibration.md")))


def _checkpoint_times(
    ckpt_path: Path | None, data: dict[str, Any], stage_results: dict[str, Any]
) -> tuple[datetime | None, datetime | None]:
    if ckpt_path is None:
        return None, None
    mtime = datetime.fromtimestamp(ckpt_path.stat().st_mtime, tz=UTC)
    stage_started = derive_stage_started(data.get("current_stage"), stage_results, data.get("timestamp"), mtime)
    return stage_started, parse_iso(data.get("timestamp")) or mtime


def _add_normalized(found: set[str], values: Iterable[object]) -> None:
    for val in values:
        if (norm := normalize_issue_num(val)) is not None:
            found.add(norm)


def _embedded_issue_nums(dir_name: str, ckpt_path: Path | None, data: dict[str, Any]) -> list[str]:
    found: set[str] = set()
    _add_normalized(found, WORKTREE_ISSUE_RE.findall(dir_name))
    _add_normalized(found, SLOT_CARD_RE.findall(dir_name))
    if ckpt_path is not None:
        stem_slot_cards = SLOT_CARD_RE.findall(ckpt_path.stem)
        if stem_slot_cards:
            _add_normalized(found, stem_slot_cards)
        else:
            _add_normalized(found, re.findall(r"(?:^|-)(\d+)(?:-|$)", ckpt_path.stem))
    ctx = _dict_field(data, "context")
    for branch_key in ("intent_branch", "plan_branch", "execution_branch"):
        branch = ctx.get(branch_key)
        if isinstance(branch, str):
            _add_normalized(found, SLOT_CARD_RE.findall(branch))
    intent_data = _dict_field(ctx, "intent_data")
    _add_normalized(found, (data.get("issue_number"), intent_data.get("issue_number")))
    for field_name in ("goal", "rationale"):
        text = intent_data.get(field_name)
        if isinstance(text, str):
            _add_normalized(found, GOAL_ISSUE_RE.findall(text))
    return sorted(found)


def _build_worktree_flow(repo: RepoTarget, entry: Path, checkpoints: list[Path]) -> WorktreeFlow:
    ckpt_path: Path | None = checkpoints[0] if checkpoints else None
    data = _read_checkpoint(ckpt_path)
    ctx = _dict_field(data, "context")
    intent_data = _dict_field(ctx, "intent_data")
    slug = _checkpoint_slug(data, ctx, entry.name)
    stage_results = _dict_field(ctx, "stage_results")
    completed_raw = data.get("completed_stages")
    has_calibration = _has_calibration_file(entry, slug)
    intent_branch = ctx.get("intent_branch")
    plan_branch = ctx.get("plan_branch")
    exec_branch = ctx.get("execution_branch")
    slug = root_slug_of(intent_branch, plan_branch, exec_branch) or slug
    stage_started, checkpoint_time = _checkpoint_times(ckpt_path, data, stage_results)
    flow_started = earliest_of(
        branch_started(intent_branch or plan_branch or exec_branch),
        ledger_first_created(entry / LEDGER_REL, slug),
    )
    commit_time, commit_subject = _git_last_commit(entry)
    return WorktreeFlow(
        repo_name=repo.name,
        path=entry.resolve(),
        dir_name=entry.name,
        slug=slug,
        current_stage=data.get("current_stage"),
        completed_stages=[str(s) for s in completed_raw] if isinstance(completed_raw, list) else [],
        timestamp=data.get("timestamp"),
        agent=ctx.get("agent"),
        model=ctx.get("model"),
        execution_branch=exec_branch,
        plan_branch=plan_branch,
        intent_branch=intent_branch,
        review_iterations_done=int(ctx.get("review_iterations_done") or 0),
        admission=_checkpoint_admission(data, ctx),
        stage_results=stage_results,
        dirty_count=_git_dirty_count(entry),
        has_calibration_file=has_calibration,
        checkpoint_path=ckpt_path,
        embedded_issue_nums=_embedded_issue_nums(entry.name, ckpt_path, data),
        intent_title=str(intent_data.get("title") or "").strip(),
        stage_started=stage_started,
        flow_started=flow_started,
        checkpoint_time=checkpoint_time,
        last_log=_last_checkpoint_log(ctx),
        last_commit_time=commit_time,
        last_commit_subject=commit_subject,
        children=_load_children(checkpoints),
    )


def _scan_worktree_entry(repo: RepoTarget, entry: Path) -> WorktreeFlow | None:
    if not entry.is_dir() or entry.name in {"main", ".git"}:
        return None
    checkpoints = _flow_checkpoints(entry)
    if not entry.name.startswith("flow-") and not checkpoints:
        return None
    return _build_worktree_flow(repo, entry, checkpoints)


def scan_worktrees(repos: list[RepoTarget]) -> list[WorktreeFlow]:
    worktrees: list[WorktreeFlow] = []
    for repo in repos:
        if not repo.multi_worktree or not repo.root.is_dir():
            continue
        for entry in sorted(repo.root.iterdir()):
            flow = _scan_worktree_entry(repo, entry)
            if flow is not None:
                worktrees.append(flow)
    return worktrees
