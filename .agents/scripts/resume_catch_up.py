from __future__ import annotations

import subprocess
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

from harness_shell import failure_text, git, git_stdout, run_captured
from resume_plan import mapping_field, recorded_plan_branch
from resume_preflight import existing_flow_worktree, read_recorded_checkpoint

FETCH_TIMEOUT_SECONDS = 120
STAGES_BEFORE_CODE = frozenset({"intent", "plan"})


def _commit_of(worktree: Path, ref: str) -> str:
    return (git_stdout(worktree, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}") or "").strip()


def _checked_out(worktree: Path) -> str:
    return (git_stdout(worktree, "symbolic-ref", "--short", "--quiet", "HEAD") or "").strip()


def resumed_branches(worktree: Path, checkpoint_data: Mapping[str, Any], from_stage: str | None) -> list[str]:
    plan = recorded_plan_branch(checkpoint_data)
    if from_stage in STAGES_BEFORE_CODE:
        return [plan] if plan else []
    context = mapping_field(checkpoint_data, "context")
    execution = str(context.get("execution_branch") or checkpoint_data.get("execution_branch") or "")
    used = [execution, plan if _checked_out(worktree) == plan else ""]
    return [branch for branch in used if branch]


def _fetch_error(worktree: Path, branch: str) -> str | None:
    refspec = f"+refs/heads/{branch}:refs/remotes/origin/{branch}"
    try:
        done = run_captured(
            ["git", "-C", str(worktree), "fetch", "--quiet", "--no-tags", "origin", refspec],
            timeout=FETCH_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return str(error)
    return None if done.returncode == 0 else failure_text(done) or f"git fetch exited {done.returncode}"


def _is_ancestor(worktree: Path, older: str, newer: str) -> bool:
    return git(worktree, "merge-base", "--is-ancestor", older, newer).returncode == 0


def _holder(worktree: Path, branch: str) -> Path | None:
    path = (git_stdout(worktree, "for-each-ref", "--format=%(worktreepath)", f"refs/heads/{branch}") or "").strip()
    return Path(path) if path else None


def _fast_forward(worktree: Path, branch: str, local: str, remote: str) -> str | None:
    behind = f"Refused (flow-branch-behind): {branch} is at {local} and origin is at {remote}"
    holder = _holder(worktree, branch)
    if holder is None:
        moved = git(worktree, "update-ref", f"refs/heads/{branch}", remote, local)
    else:
        # why: finished stages leave untracked knowledge files behind, and git itself refuses to overwrite one
        changes = git_stdout(holder, "status", "--porcelain", "--untracked-files=no")
        if changes is None or changes.strip():
            listed = ", ".join(line[3:] for line in (changes or "").splitlines()) or "its status could not be read"
            return f"{behind}, but {holder} has uncommitted changes ({listed}); commit or remove them, then resume."
        moved = git(holder, "merge", "--ff-only", "--quiet", remote)
    if moved.returncode != 0:
        return f"{behind}, and the fast-forward failed: {failure_text(moved)}"
    return None


def _branch_refusal(worktree: Path, branch: str, log: Callable[[str], None]) -> str | None:
    local = _commit_of(worktree, f"refs/heads/{branch}")
    if not local:
        return None
    if error := _fetch_error(worktree, branch):
        # why: a branch that is gone on origin is named with its backup by the resume preflight
        if "couldn't find remote ref" in error:
            return None
        return f"Refused (flow-branch-unread): could not read {branch} on origin ({error}); resume again."
    remote = _commit_of(worktree, f"refs/remotes/origin/{branch}")
    if _is_ancestor(worktree, remote, local):
        return None
    if not _is_ancestor(worktree, local, remote):
        return (
            f"Refused (flow-branch-diverged): {branch} has moved on both sides: the flow worktree is at {local}, "
            f"origin is at {remote}. The flow's next push would be refused; join both with an ordinary merge in "
            f"{_holder(worktree, branch) or worktree}, then resume."
        )
    if refusal := _fast_forward(worktree, branch, local, remote):
        return refusal
    log(f"Fast-forwarded {branch} from {local[:12]} to origin's {remote[:12]} before the resume.")
    return None


def catch_up_refusal(
    worktree: Path,
    slug: str,
    checkpoint: Path | None,
    from_stage: str | None,
    retired: Iterable[str] = (),
    log: Callable[[str], None] = print,
) -> str | None:
    flow_wt = existing_flow_worktree(worktree, slug)
    if not flow_wt.is_dir() or git(flow_wt, "remote", "get-url", "origin").returncode != 0:
        return None
    exempt = set(retired)
    checkpoint_data = read_recorded_checkpoint(checkpoint, flow_wt, slug)
    refusals = [
        _branch_refusal(flow_wt, branch, log)
        for branch in resumed_branches(flow_wt, checkpoint_data, from_stage)
        if branch not in exempt
    ]
    return "\n".join(refusal for refusal in refusals if refusal) or None
