#!/usr/bin/env python3
from __future__ import annotations

import argparse
import functools
import shlex
import subprocess
import sys
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

import harness_bootstrap
import batch_readiness_commit
import clean_workspace
import harness_root_guard
from cleanup_backup import delete_on_origin
from cleanup_guard import CleanupDeferred, CleanupGuard
from harness_shell import git
from post_merge_prune_heads import prune_leftover_worktrees, prune_merged_heads
from post_merge_prune_intents import (
    ATTEMPT_SUFFIX,
    FINISHED_PR_STATES,
    GITHUB_REMOTE,
    INTENT_SEGMENT,
    SUPERSEDES_MARK,
    GhCli,
    Intent,
    PullSource,
    backup,
    base_slug,
    common_dir,
    gather_intents,
    gh_repo_of,
    git_lines,
    intent_prefix_of_pull,
    intent_segment,
    local_branches,
    merged_prefix,
    origin_branches,
    refusal,
    unmerged_calibrated_branches,
    worktrees,
)
from post_merge_prune_plans import handle_all
from post_merge_prune_superseded import PruneContext, PruneOutcome, fetch_open_pulls

ROOT = harness_bootstrap.ROOT

BatchSettle = Callable[[Path], int]

__all__ = [
    "ATTEMPT_SUFFIX",
    "FINISHED_PR_STATES",
    "GITHUB_REMOTE",
    "INTENT_SEGMENT",
    "GhCli",
    "Intent",
    "backup",
    "base_slug",
    "common_dir",
    "gather_intents",
    "gh_repo_of",
    "git_lines",
    "intent_segment",
    "SUPERSEDES_MARK",
    "intent_prefix_of_pull",
    "local_branches",
    "merged_prefix",
    "origin_branches",
    "refusal",
    "unmerged_calibrated_branches",
    "worktrees",
]

DEFAULT_BACKUP_DIR = ROOT / "todo" / "stale-worktree-backups"
APPS = ROOT / "apps"
KNOWN_REPOS = ("holon-agentic-coder", "holon-coherence")
SCRIPT_COMMAND = ("uv", "run", "python", ".agents/scripts/post_merge_prune.py")


def delete_local_branches(repo: Path | str, branches: list[str]) -> None:
    if branches:
        git(repo, "branch", "-D", *branches, check=False)


def delete_origin_branches(repo: Path | str, branches: list[str]) -> None:
    if branches:
        delete_on_origin(repo, branches)


def prune_intent(
    guard: CleanupGuard, repo: Path | str, intent: Intent, backup_dir: Path, preserved: Iterable[str] = ()
) -> None:
    bundle = backup(repo, intent, backup_dir, guard.baseline_dir)
    if bundle is not None:
        print(f"backed up {intent.prefix} to {bundle}")
    for place in intent.worktrees:
        guard.require_no_live_flow()
        git(repo, "worktree", "remove", "--force", str(place), check=False)
    preserved_set = set(preserved)
    for branch in sorted(preserved_set):
        print(
            f"PRESERVED CALIBRATED: {branch} "
            "(calibration report not on origin/main; run 'holon calibrate-follow-up' to land it)"
        )
    flow_local = [intent.flow_branch] if intent.flow_branch in local_branches(repo) else []
    guard.require_no_live_flow()
    delete_local_branches(repo, [b for b in intent.local + flow_local if b not in preserved_set])
    flow_remote = [intent.flow_branch] if intent.flow_branch in origin_branches(repo) else []
    guard.require_no_live_flow()
    delete_origin_branches(repo, [b for b in intent.remote + flow_remote if b not in preserved_set])


def remaining(
    repo: Path | str, intents: Iterable[Intent], preserved_by_prefix: dict[str, set[str]] | None = None
) -> list[str]:
    git(repo, "worktree", "prune", check=False)
    git(repo, "fetch", "origin", "--prune", check=False)
    locals_, remotes = local_branches(repo), origin_branches(repo)
    preserved_by_prefix = preserved_by_prefix or {}
    left = []
    for intent in intents:
        preserved = preserved_by_prefix.get(intent.prefix, set())
        names = (intent.prefix, intent.flow_branch)
        left += [b for b in locals_ if (b.startswith(intent.prefix) or b == intent.flow_branch) and b not in preserved]
        left += [f"origin/{b}" for b in remotes if (b.startswith(names[0]) or b == names[1]) and b not in preserved]
        left += [f"worktree {place}" for place in intent.worktrees if place.exists()]
    return left


def is_git_directory(path: Path | str) -> bool:
    return Path(path).is_dir() and git(path, "rev-parse", "--git-dir", check=False).returncode == 0


def resolve_repo(raw: Path) -> Path | None:
    if is_git_directory(raw):
        return raw
    if str(raw) in KNOWN_REPOS and is_git_directory(APPS / str(raw)):
        return APPS / str(raw)
    return None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="post_merge_prune.py")
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--pr", dest="prs", type=int, action="append", required=True)
    parser.add_argument("--supersedes", dest="supersedes", type=int, action="append", default=[])
    parser.add_argument("--close-superseded", action="store_true")
    parser.add_argument("--gh-repo")
    parser.add_argument("--backup-dir", type=Path, default=DEFAULT_BACKUP_DIR)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--harness-root", type=Path, default=ROOT)
    parser.add_argument("--todo-recent-hours", type=float, default=clean_workspace.DEFAULT_TODO_RECENT_HOURS)
    parser.add_argument("--force-delete-calibrated", action="store_true")
    parser.add_argument("--no-sweep", action="store_true")
    return parser


def sweep_skip_reason(args: argparse.Namespace, failed: bool) -> str | None:
    if args.no_sweep:
        return "--no-sweep"
    if failed:
        return "an intent was refused"
    return None


def clean_transients(
    args: argparse.Namespace,
    pr_states: dict[tuple[str, str], str],
    slugs: set[str],
    processes: list[str],
    skip_reason: str | None,
) -> bool:
    root, dry_run, hours = args.harness_root, args.dry_run, args.todo_recent_hours
    flow_removed, flow_kept = clean_workspace.clean_flow_todo_files(root, slugs, dry_run, hours, commands=processes)
    swept = [] if skip_reason else clean_workspace.clean_todo_files(root, dry_run, hours, commands=processes)[0]
    subagent_kept: list[str] = []
    subagent_removed = clean_workspace.clean_subagent_files(
        root,
        dry_run,
        lambda gh_repo, number: pr_states.get((gh_repo.rsplit("/", 1)[-1], number)),
        archive=True,
        recent_hours=hours,
        scope=clean_workspace.SubagentScope(only_prs=frozenset(pr_states), only_slugs=frozenset(slugs)),
        kept=subagent_kept,
        commands=processes,
    )
    expired_archives = [] if skip_reason else clean_workspace.prune_archived_subagent_bundles(root, dry_run)
    subagent_removed += expired_archives
    report = [f"TODO REMOVED: {name}" for name in flow_removed + swept]
    report += [f"TODO KEPT: {name}" for name in flow_kept]
    report += [f"SUBAGENT REMOVED: {name}" for name in subagent_removed]
    report += [f"SUBAGENT KEPT: {name}" for name in subagent_kept]
    if not flow_removed + swept:
        report.append("TODO REMOVED: nothing")
    if skip_reason:
        report.append(f"SWEEP: skipped ({skip_reason})")
    else:
        report.append(f"SWEEP: {len(swept) + len(expired_archives)} file(s)")
    for line in report:
        print(line)
    return not any("could not remove" in line for line in report)


def _workspace_refused(args: argparse.Namespace) -> bool:
    refusals = [
        harness_root_guard.real_workspace_refusal("post_merge_prune", label, path)
        for label, path in (("--harness-root", args.harness_root), ("--backup-dir", args.backup_dir))
    ]
    if any(refusals):
        print("\n".join(refusal for refusal in refusals if refusal), file=sys.stderr)
        return True
    return False


def _finish(context: PruneContext, outcome: PruneOutcome, transients_clean: bool) -> int:
    if context.args.dry_run:
        print(f"DRY RUN: {len(outcome.targets)} intent(s) matched; nothing deleted")
        return 1 if outcome.failed or not transients_clean else 0
    left = remaining(context.repo, outcome.targets, preserved_by_prefix=outcome.preserved_by_prefix)
    for item in left:
        print(f"REMAINING: {item}")
    if left or outcome.failed or not transients_clean:
        print("POST-MERGE PRUNE FAILED: a merged intent's branches or files remain; do not report the post-merge done")
        return 1
    print(f"PRUNED CLEAN: {len(outcome.targets)} intent(s) gone locally and on origin")
    return 0


def settle_batch_rows(root: Path) -> int:
    return batch_readiness_commit.settle(root)


def report_batch_rows(root: Path, settle: BatchSettle) -> None:
    try:
        code = settle(root)
    # why: a failed row landing must be reported but never undo the finished prune
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        print(f"BATCH-READINESS ROWS NOT SETTLED: {error}; run batch_readiness_commit.py by hand")
        return
    if code != 0:
        print(f"BATCH-READINESS ROWS NOT SETTLED: exit {code}; run batch_readiness_commit.py by hand")


def main(
    argv: Sequence[str] | None = None,
    github: PullSource | None = None,
    processes: list[str] | None = None,
    batch_settle: BatchSettle | None = None,
) -> int:
    args = build_parser().parse_args(argv)
    repo = resolve_repo(args.repo)
    if repo is None:
        print(
            f"post_merge_prune: --repo {args.repo} is not a git directory; pass apps/<repo> "
            f"(apps/{' or apps/'.join(KNOWN_REPOS)})",
            file=sys.stderr,
        )
        return 2
    if _workspace_refused(args):
        return 2
    guard = CleanupGuard(args.harness_root, repo)
    try:
        code = _prune(args, repo, guard, github, processes)
    except CleanupDeferred as reason:
        code = guard.defer(shlex.join([*SCRIPT_COMMAND, *(sys.argv[1:] if argv is None else argv)]), reason)
    if batch_settle is not None and not args.dry_run:
        report_batch_rows(args.harness_root, batch_settle)
    return code


def _prune(
    args: argparse.Namespace,
    repo: Path,
    guard: CleanupGuard,
    github: PullSource | None,
    processes: list[str] | None,
) -> int:
    if not args.dry_run:
        guard.require_no_live_flow()
    github = github or GhCli(args.gh_repo or gh_repo_of(repo))
    processes = clean_workspace._list_process_commands() if processes is None else processes
    fetched = git(repo, "fetch", "origin", "--prune", check=False)
    if fetched.returncode != 0:
        # why: a bundle made from outdated tracking refs lacks the commits that only origin has
        print(f"FETCH FAILED: {fetched.stderr.strip()}; nothing is deleted, run it again")
        return 1
    open_pulls = fetch_open_pulls(github)
    repo_key = (args.gh_repo or getattr(github, "gh_repo", None) or Path(repo).resolve().name).rsplit("/", 1)[-1]
    prune_fn = functools.partial(prune_intent, guard)
    context = PruneContext(args, repo, github, open_pulls, processes, repo_key, prune_fn, guard)
    outcome = PruneOutcome()
    handle_all(context, outcome)
    prune_leftover_worktrees(context, outcome, processes)
    prune_merged_heads(context, outcome)
    skip_reason = sweep_skip_reason(args, outcome.sweep_blocked)
    transients_clean = clean_transients(args, outcome.pr_states, outcome.cleared_slugs, processes, skip_reason)
    return _finish(context, outcome, transients_clean)


if __name__ == "__main__":
    sys.exit(main(batch_settle=settle_batch_rows))
