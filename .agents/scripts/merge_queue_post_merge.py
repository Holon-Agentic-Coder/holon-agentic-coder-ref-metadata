from __future__ import annotations

from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import harness_bootstrap
import engine_in_use
import harness_lock
import harness_root_guard
import harness_shell
import merge_queue_watcher_post as post_helper
import post_merge_prune
import project_cards
from cleanup_guard import DEFERRED_EXIT
from merge_queue_watcher_post import IssueUpdate, MergedPull, RepoApplyResult
from project_cards import GhRunner

HARNESS_ROOT = harness_bootstrap.ROOT
INSTALL_LOCK_NAME = "post-merge-install.lock"
INSTALL_LOCK_TIMEOUT = 3600.0
POSTPONED_EXIT = 4

CmdRunner = Callable[[Sequence[str], Path], tuple[int, str, str]]


@dataclass
class _BatchCtx:
    root: Path
    repo: str
    runner: CmdRunner
    gh: GhRunner
    steps: list[str] = field(default_factory=list)
    alerts: list[str] = field(default_factory=list)

    @property
    def repo_name(self) -> str:
        return self.repo.rsplit("/", 1)[-1]


def _uv_py(script: str, *args: str) -> list[str]:
    return ["uv", "run", "python", script, *args]


def _lines(out: str, err: str) -> list[str]:
    return [line.strip() for line in f"{out}\n{err}".splitlines() if line.strip()]


def _first_detail(out: str, err: str, fallback: str) -> str:
    found = _lines(out, err)
    return found[0] if found else fallback


def _run_gate(ctx: _BatchCtx, label: str, cmd: list[str], prefix: str, fallback: str) -> None:
    rc, out, err = ctx.runner(cmd, ctx.root)
    if rc == 0:
        ctx.steps.append(f"{label}:ok")
        return
    ctx.steps.append(f"{label}:exit-{rc}")
    matched = [line for line in _lines(out, err) if line.startswith(prefix)]
    ctx.alerts.extend(matched or [fallback.format(rc=rc)])


def _main_ci_step(ctx: _BatchCtx, prs: Sequence[MergedPull]) -> tuple[bool, str]:
    pr_args = [arg for pr in prs for arg in ("--pr", str(pr.number))]
    rc, out, err = ctx.runner(_uv_py(".agents/scripts/main_ci_check.py", "--repo", ctx.repo, *pr_args), ctx.root)
    found = _lines(out, err)
    if rc == 0:
        ctx.steps.append("main_ci_check:green")
        return True, "MAIN GREEN"
    if rc == 1 or any("MAIN RED" in line for line in found):
        ctx.steps.append("main_ci_check:red")
        red_lines = [line for line in found if line.startswith(("MAIN RED:", "HOLD LAUNCHES:"))]
        ctx.alerts.extend(red_lines or [f"MAIN RED: {ctx.repo} CI check failed (exit {rc})"])
        return False, "MAIN RED"
    ctx.steps.append(f"main_ci_check:exit-{rc}")
    ctx.alerts.append(f"main CI unconfirmed for {ctx.repo}: {_first_detail(out, err, f'exit {rc}')}")
    return False, f"MAIN CI UNCONFIRMED (exit {rc})"


def _postponed(ctx: _BatchCtx) -> RepoApplyResult | None:
    users = engine_in_use.reasons(ctx.root)
    if not users:
        return None
    named = f"POSTPONED {ctx.repo}: fast-forward, install and cleanup wait until nothing uses holon: {', '.join(users)}"
    return RepoApplyResult(ctx.repo, [], False, POSTPONED_EXIT, alerts=[named], steps=["postponed"])


def _sync_step(ctx: _BatchCtx) -> RepoApplyResult | None:
    command = _uv_py(".agents/scripts/sync_main.py", str(ctx.root / "apps" / ctx.repo_name / "main"))
    rc, out, err = ctx.runner(command, ctx.root)
    if rc == 0:
        ctx.steps.append("sync_main:ok")
        return None
    ctx.steps.append(f"sync_main:exit-{rc}")
    ctx.alerts.append(f"sync_main failed for {ctx.repo}: {_first_detail(out, err, f'exit {rc}')}")
    return RepoApplyResult(ctx.repo, [], False, 1, alerts=ctx.alerts, steps=ctx.steps)


def _install_step(ctx: _BatchCtx) -> None:
    holon_cmd = _uv_py(".agents/skills/install_holon/scripts/install_holon.py", "--holon-only", "--no-sync")
    coh_cmd = _uv_py(".agents/skills/install_coherence/scripts/install_coherence.py", "--no-sync")
    cmd = {"holon-agentic-coder": holon_cmd, "holon-coherence": coh_cmd}.get(ctx.repo_name)
    if cmd is None:
        return
    lock_file = ctx.root / ".subagent" / INSTALL_LOCK_NAME
    lock_file.parent.mkdir(parents=True, exist_ok=True)
    with harness_lock.exclusive_file_lock(lock_file, INSTALL_LOCK_TIMEOUT):
        rc, out, err = ctx.runner(cmd, ctx.root)
    ctx.steps.append(f"install_{ctx.repo_name}:ok" if rc == 0 else f"install_{ctx.repo_name}:exit-{rc}")
    if rc != 0:
        ctx.alerts.append(f"install failed for {ctx.repo_name}: {_first_detail(out, err, f'exit {rc}')}")


def _ledger_promotion_step(ctx: _BatchCtx) -> None:
    cmd = _uv_py(".agents/scripts/ledger_promotion.py", "--root", str(ctx.root), "--repo", ctx.repo)
    rc, out, err = ctx.runner(cmd, ctx.root)
    found = [line for line in _lines(out, err) if line.startswith("LEDGER PROMOTION")]
    ctx.steps.append("ledger_promotion:ok" if rc == 0 else f"ledger_promotion:exit-{rc}")
    if rc != 0:
        ctx.alerts.extend(found or [f"LEDGER PROMOTION {ctx.repo}: failed (exit {rc})"])


def _process_issue(
    ctx: _BatchCtx, ref: project_cards.IssueRef, pr: MergedPull, ci_green: bool, ci_status: str
) -> IssueUpdate:
    try:
        return post_helper.update_issue_for_pr(ctx.gh, ref, pr, ci_green=ci_green, ci_status=ci_status)
    except RuntimeError as error:
        ctx.alerts.append(f"issue {ref} not updated after PR #{pr.number}: {error}")
        return IssueUpdate(str(ref), "failed")


def _prune_step_name(rc: int) -> str:
    return "post_merge_prune:" + {0: "ok", DEFERRED_EXIT: "deferred"}.get(rc, f"exit-{rc}")


def _prune_step(
    ctx: _BatchCtx,
    prs: Sequence[MergedPull],
    github: post_merge_prune.PullSource | None,
    processes: list[str] | None,
) -> tuple[bool, int]:
    if not prs:
        return False, 0
    if github is not None or processes is not None:
        rc = post_helper.prune_merged_prs(ctx.root, ctx.repo, prs, dry_run=False, github=github, processes=processes)
        ctx.steps.append(_prune_step_name(rc))
        return True, rc
    pr_args = [arg for pr in prs for arg in ("--pr", str(pr.number))]
    cmd = _uv_py(
        ".agents/scripts/post_merge_prune.py",
        "--repo",
        f"apps/{ctx.repo_name}",
        *pr_args,
        "--gh-repo",
        ctx.repo,
        "--harness-root",
        str(ctx.root),
        "--backup-dir",
        str(ctx.root / "todo" / "stale-worktree-backups"),
        "--no-sweep",
    )
    rc, out, err = ctx.runner(cmd, ctx.root)
    ctx.steps.append(_prune_step_name(rc))
    if rc == DEFERRED_EXIT:
        deferral = next((line for line in _lines(out, err) if line.startswith("CLEANUP DEFERRED")), "CLEANUP DEFERRED")
        ctx.alerts.append(f"{ctx.repo}: {deferral}")
    elif rc != 0:
        ctx.alerts.append(f"post_merge_prune failed for {ctx.repo}: {_first_detail(out, err, f'exit {rc}')}")
    return True, rc


def apply_post_merge_batch(
    root: Path,
    repo: str,
    prs: Sequence[MergedPull],
    *,
    dry_run: bool = False,
    github: post_merge_prune.PullSource | None = None,
    processes: list[str] | None = None,
    issue_gh: GhRunner = project_cards.run_gh,
    cmd_runner: CmdRunner | None = None,
    handled: Collection[int] = (),
) -> RepoApplyResult:
    if dry_run or (cmd_runner is None and not (root / ".agents" / "scripts").is_dir()):
        return post_helper.apply_repo_batch(
            root, repo, prs, dry_run=dry_run, github=github, processes=processes, issue_gh=issue_gh
        )
    if refusal := harness_root_guard.real_workspace_refusal("merge_queue_watcher", "--root", root):
        raise RuntimeError(refusal)
    ctx = _BatchCtx(root=root, repo=repo, runner=cmd_runner or harness_shell.run_cmd, gh=issue_gh)
    if postponed := _postponed(ctx):
        return postponed
    ci_green, ci_status = _main_ci_step(ctx, prs)
    # why: the wait for the CI takes minutes, and a flow can have started meanwhile
    if refused := _postponed(ctx) or _sync_step(ctx):
        return refused
    _install_step(ctx)
    req_cmd = _uv_py(".agents/scripts/check_required_checks.py", "--repo", repo)
    req_fb = f"REQUIRED CHECKS MISSING: {repo} (exit {{rc}})"
    _run_gate(ctx, "check_required_checks", req_cmd, "REQUIRED CHECKS", req_fb)
    ty_cmd = _uv_py(".agents/scripts/check_ty_pins.py", "--repo", "harness", "--repo", ctx.repo_name)
    _run_gate(ctx, "check_ty_pins", ty_cmd, "TY PIN", f"TY PIN check failed for {ctx.repo_name} (exit {{rc}})")
    prs, promotions = post_helper.split_ledger_promotions(prs)
    if promotions:
        numbers = ",".join(f"#{pr.number}" for pr in promotions)
        ctx.steps.append(f"ledger_promotion_prs:{numbers}:ledger promotion, nothing to prune")
    updates: list[IssueUpdate] = []
    for pr in prs:
        if pr.number in handled:
            continue
        refs = post_helper.find_issues_for_pr(root, pr, repo)
        if not refs:
            ctx.alerts.append(f"PR #{pr.number} ({pr.head_ref}): no issue identified; skipped issue closure")
            continue
        updates.extend(_process_issue(ctx, ref, pr, ci_green, ci_status) for ref in refs)
    pruned, prune_exit = _prune_step(ctx, prs, github, processes)
    _ledger_promotion_step(ctx)
    return RepoApplyResult(
        repo, updates, pruned, prune_exit, alerts=ctx.alerts, steps=ctx.steps, main_ci_state=ci_status
    )
