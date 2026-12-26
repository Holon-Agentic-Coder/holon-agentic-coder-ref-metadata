from __future__ import annotations

import contextlib
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from harness_shell import git_stdout
from launch_readiness_paths import parse_touch_set


def read_flow_checkpoint(checkpoint: Path | None) -> dict[str, Any]:
    if checkpoint is None or not checkpoint.is_file():
        return {}
    with contextlib.suppress(OSError, ValueError):
        data = json.loads(checkpoint.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    return {}


def mapping_field(data: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    value = data.get(key)
    return value if isinstance(value, Mapping) else {}


def resolve_plan_ref(worktree: Path, plan_branch: str) -> str | None:
    if plan_branch:
        for ref in (f"refs/heads/{plan_branch}", f"refs/remotes/origin/{plan_branch}"):
            if git_stdout(worktree, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}") is not None:
                return ref
    if git_stdout(worktree, "rev-parse", "--verify", "--quiet", "HEAD^{commit}") is not None:
        return "HEAD"
    return None


def recorded_plan_branch(checkpoint_data: Mapping[str, Any]) -> str:
    context = mapping_field(checkpoint_data, "context")
    return str(context.get("plan_branch") or checkpoint_data.get("plan_branch") or "")


def recorded_base(checkpoint_data: Mapping[str, Any]) -> str:
    admission = mapping_field(checkpoint_data, "admission")
    return str(checkpoint_data.get("base_sha") or admission.get("base_sha") or "")


def recorded_plan_files(worktree: Path, plan_branch: str) -> dict[str, set[str]]:
    parts = plan_branch.removesuffix("/_").split("/")
    ref = resolve_plan_ref(worktree, plan_branch)
    found: dict[str, set[str]] = {}
    for depth in range(2, len(parts) + 1):
        rel = f"plans/{'/'.join(parts[:depth])}.md"
        on_disk = (worktree / rel).read_text(encoding="utf-8", errors="replace") if (worktree / rel).is_file() else ""
        published = (git_stdout(worktree, "show", f"{ref}:{rel}") or "") if ref else ""
        found[rel] = parse_touch_set(on_disk) | parse_touch_set(published)
    return found
