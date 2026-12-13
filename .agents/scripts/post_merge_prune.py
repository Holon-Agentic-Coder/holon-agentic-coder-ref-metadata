#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agents" / "skills" / "clean_workspace" / "scripts"))

import clean_workspace  # noqa: E402
import harness_root_guard  # noqa: E402
from harness_shell import git  # noqa: E402
from post_merge_prune_intents import (  # noqa: E402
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


def delete_local_branches(repo: Path | str, branches: list[str]) -> None:
    if branches:
        git(repo, "branch", "-D", *branches, check=False)


def delete_origin_branches(repo: Path | str, branches: list[str]) -> None:
    if branches:
        git(repo, "push", "origin", "--delete", *branches, check=False)


def prune_intent(repo: Path | str, intent: Intent, backup_dir: Path, preserved: Iterable[str] = ()) -> None:
    if intent.superseded_attempt:
        print(f"backed up {intent.prefix} to {backup(repo, intent, backup_dir)}")
    for place in intent.worktrees:
        git(repo, "worktree", "remove", "--force", str(place), check=False)
    preserved_set = set(preserved)
    for branch in sorted(preserved_set):
        print(
            f"PRESERVED CALIBRATED: {branch} "
            "(calibration report not on origin/main; run 'holon calibrate-follow-up' to land it)"
        )
    flow_local = [intent.flow_branch] if intent.flow_branch in local_branches(repo) else []
    delete_local_branches(repo, [b for b in intent.local + flow_local if b not in preserved_set])
    flow_remote = [intent.flow_branch] if intent.flow_branch in origin_branches(repo) else []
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
    parser.add_argument("--gh-repo")
    parser.add_argument("--backup-dir", type=Path, default=DEFAULT_BACKUP_DIR)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--harness-root", type=Path, default=ROOT)
    parser.add_argument("--todo-recent-hours", type=float, default=clean_workspace.DEFAULT_TODO_RECENT_HOURS)
    parser.add_argument("--force-delete-calibrated", action="store_true")
    parser.add_argument("--no-sweep", action="store_true")
    parser.add_argument("--supersedes", type=int, action="append", default=None)
    parser.add_argument("--close-superseded", action="store_true")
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


@dataclass
class _PruneContext:
    args: argparse.Namespace
    repo: Path
    github: PullSource
    open_heads: set[str]
    processes: list[str]
    repo_key: str


@dataclass
class _PruneOutcome:
    failed: bool = False
    targets: list[Intent] = field(default_factory=list)
    preserved_by_prefix: dict[str, set[str]] = field(default_factory=dict)
    pr_states: dict[tuple[str, str], str] = field(default_factory=dict)
    cleared_slugs: set[str] = field(default_factory=set)


def _workspace_refused(args: argparse.Namespace) -> bool:
    refusals = [
        harness_root_guard.real_workspace_refusal("post_merge_prune", label, path)
        for label, path in (("--harness-root", args.harness_root), ("--backup-dir", args.backup_dir))
    ]
    if any(refusals):
        print("\n".join(refusal for refusal in refusals if refusal), file=sys.stderr)
        return True
    return False


def _print_dry_run(intent: Intent, preserved: set[str]) -> None:
    kind = "earlier attempt" if intent.superseded_attempt else "merged intent"
    for branch in sorted(preserved):
        print(f"PRESERVED CALIBRATED: {branch} (calibration report not on origin/main)")
    local_del = [b for b in intent.local if b not in preserved]
    origin_del = [b for b in intent.remote if b not in preserved]
    print(f"would delete {kind} {intent.prefix}: local={local_del} origin={origin_del}")
    print(f"would remove worktrees {[str(place) for place in intent.worktrees]}")


def _handle_intent(
    context: _PruneContext, outcome: _PruneOutcome, number: int, intent: Intent, reason: str | None
) -> None:
    args, repo = context.args, context.repo
    outcome.targets.append(intent)
    preserved = set() if args.force_delete_calibrated else unmerged_calibrated_branches(repo, intent)
    if preserved:
        outcome.preserved_by_prefix[intent.prefix] = preserved
    if reason:
        print(f"REFUSED: {intent.prefix} (PR #{number}): {reason}")
        outcome.failed = True
    elif args.dry_run:
        _print_dry_run(intent, preserved)
    else:
        prune_intent(repo, intent, args.backup_dir, preserved=preserved)


def _pull_field(context: _PruneContext, number: int, field: str) -> str:
    try:
        return str(context.github.pull(number).get(field) or "")
    except Exception:  # noqa: BLE001  # why: a superseded PR may be absent from the API entirely
        return ""


def _close_superseded(context: _PruneContext, number: int, superseded: list[int]) -> None:
    for sup in superseded:
        if _pull_field(context, sup, "state") != "OPEN":
            continue
        if context.args.dry_run:
            print(f"would close superseded PR #{sup} (merged PR #{number})")
            continue
        context.github.close(sup, f"Superseded by merged PR #{number}")
        print(f"CLOSED SUPERSEDED: #{sup} by #{number}")


def _supersede_prefixes(context: _PruneContext, superseded: list[int]) -> list[str]:
    prefixes: list[str] = []
    for sup in superseded:
        segment = intent_segment(_pull_field(context, sup, "headRefName"))
        if segment:
            prefixes.append(segment)
    return prefixes


def _handle_pr(context: _PruneContext, outcome: _PruneOutcome, number: int) -> None:
    prefix, problem = merged_prefix(context.github, number)
    if problem or prefix is None:
        print(f"REFUSED: {problem}")
        outcome.failed = True
        return
    body = _pull_field(context, number, "body")
    superseded = sorted({*(context.args.supersedes or ()), *(int(match) for match in SUPERSEDES_MARK.findall(body))})
    if superseded and context.args.close_superseded and _pull_field(context, number, "state") == "MERGED":
        _close_superseded(context, number, superseded)
        context.open_heads = context.github.open_head_refs()
    intents = gather_intents(context.repo, prefix, _supersede_prefixes(context, superseded))
    reasons = [refusal(context.repo, intent, context.open_heads, context.processes) for intent in intents]
    if not any(reasons):
        outcome.pr_states[(context.repo_key, str(number))] = context.github.pull(number)["state"]
        outcome.cleared_slugs.update(intent.slug for intent in intents)
    for intent, reason in zip(intents, reasons, strict=True):
        _handle_intent(context, outcome, number, intent, reason)


def _finish(context: _PruneContext, outcome: _PruneOutcome, transients_clean: bool) -> int:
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


def main(
    argv: Sequence[str] | None = None, github: PullSource | None = None, processes: list[str] | None = None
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
    github = github or GhCli(args.gh_repo or gh_repo_of(repo))
    processes = clean_workspace._list_process_commands() if processes is None else processes
    git(repo, "fetch", "origin", "--prune", check=False)
    open_heads = github.open_head_refs()
    repo_key = (args.gh_repo or getattr(github, "gh_repo", None) or Path(repo).resolve().name).rsplit("/", 1)[-1]
    context = _PruneContext(args, repo, github, open_heads, processes, repo_key)
    outcome = _PruneOutcome()
    for number in args.prs:
        _handle_pr(context, outcome, number)
    skip_reason = sweep_skip_reason(args, outcome.failed)
    transients_clean = clean_transients(args, outcome.pr_states, outcome.cleared_slugs, processes, skip_reason)
    return _finish(context, outcome, transients_clean)


if __name__ == "__main__":
    sys.exit(main())
