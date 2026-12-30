#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import json
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import harness_bootstrap
import archive_old_project_done
import harness_shell
import merge_handover
import merge_push
import merge_queue_post_merge
import merge_queue_watcher_gh as gh_helper
import post_merge_prune
import project_cards
import timestamps
from cleanup_guard import DEFERRED_EXIT
from merge_queue_post_merge import POSTPONED_EXIT, CmdRunner
from merge_queue_watcher_gh import GhRunner, run_gh_args
from merge_queue_watcher_post import MergedPull, RepoApplyResult
from merge_watch_state import (
    WATCHER_PID,
    advance_cursor,
    is_reported,
    load_state,
    locked,
    push_problem,
    record_polling,
    remember_reported,
    save_state,
)

ROOT = harness_bootstrap.ROOT
HARNESS_REPO = "Holon-Agentic-Coder/holon-agentic-coder-ref-metadata"
DEFAULT_REPOS: tuple[str, ...] = (
    "Holon-Agentic-Coder/holon-agentic-coder",
    "Holon-Agentic-Coder/holon-coherence",
    HARNESS_REPO,
)
STATUS_MAX_AGE_SECONDS = 600
DEFAULT_STATE_REL = Path(".subagent") / "merge_queue_watcher_state.json"
QUEUE_HISTORY_LIMIT = 3
# why: the steps wait many minutes for the CI of main, and a listener that waits with them misses the next merge
ONLY_QUEUES = "NOTE: --apply runs no post-merge steps while listening: whoever takes a merge from the queue does them"

ApplyBatch = Callable[[str, Sequence[MergedPull]], RepoApplyResult]


@dataclass(frozen=True)
class RepoPollResult:
    repo: str
    merges: list[MergedPull]
    queue_length: int
    queue_history: list[int]
    queue_rising: bool
    baselined: bool = False


@dataclass(frozen=True)
class PollReport:
    polled_at: str
    batches: list[RepoPollResult]
    errors: list[str]


def default_state_path(root: Path = ROOT) -> Path:
    return root / DEFAULT_STATE_REL


def _updated_queue_history(repo_state: dict[str, Any], queue_length: int) -> tuple[list[int], bool]:
    raw_history = repo_state.get("queue_history")
    history = [int(x) for x in raw_history if isinstance(x, int)] if isinstance(raw_history, list) else []
    history = (history + [queue_length])[-QUEUE_HISTORY_LIMIT:]
    rising = len(history) == QUEUE_HISTORY_LIMIT and history[0] < history[1] < history[2]
    return history, rising


def poll_repo(
    repo: str,
    repo_state: dict[str, Any],
    polled_at: str,
    *,
    since: str | None = None,
    gh_call: GhRunner = run_gh_args,
) -> RepoPollResult:
    last_seen = repo_state.get("last_seen_merged_at") or since
    if not last_seen:
        pulls, queue_length = gh_helper.collect_pages(
            gh_call, repo, f"repo:{repo} is:pr is:merged base:main sort:updated-desc", paginate=False
        )
        history, rising = _updated_queue_history(repo_state, queue_length)
        repo_state["queue_history"] = history
        if pulls:
            newest = max(pulls, key=lambda pr: (pr.merged_at, pr.number))
            repo_state["last_seen_merged_at"] = newest.merged_at
            repo_state["last_seen_prs"] = [pr.number for pr in pulls if pr.merged_at == newest.merged_at]
        else:
            repo_state["last_seen_merged_at"] = polled_at
            repo_state["last_seen_prs"] = []
        return RepoPollResult(repo, [], queue_length, history, rising, baselined=True)

    search_query = f"repo:{repo} is:pr is:merged base:main merged:>={last_seen}"
    pulls, queue_length = gh_helper.collect_pages(gh_call, repo, search_query, paginate=True)
    history, rising = _updated_queue_history(repo_state, queue_length)
    repo_state["queue_history"] = history
    seen_prs = repo_state.get("last_seen_prs") or []
    found = gh_helper.filter_new_merges(pulls, str(last_seen), [int(x) for x in seen_prs if isinstance(x, int)])
    merges = [pr for pr in found if not is_reported(repo_state, pr.number)]
    if not merges:
        advance_cursor(repo_state, found)
    return RepoPollResult(repo, merges, queue_length, history, rising, baselined=False)


def poll_once(
    *,
    repos: Sequence[str] = DEFAULT_REPOS,
    state_path: Path,
    since: str | None = None,
    gh_call: GhRunner = run_gh_args,
    now_fn: Callable[[], datetime] = harness_shell.utc_now,
    apply_fn: ApplyBatch | None = None,
) -> tuple[PollReport, list[RepoApplyResult]]:
    with locked(state_path):
        return _poll_locked(repos, state_path, since, gh_call, now_fn, apply_fn)


def _poll_locked(
    repos: Sequence[str],
    state_path: Path,
    since: str | None,
    gh_call: GhRunner,
    now_fn: Callable[[], datetime],
    apply_fn: ApplyBatch | None,
) -> tuple[PollReport, list[RepoApplyResult]]:
    polled_at = now_fn().strftime(harness_shell.STAMP_FORMAT)
    state = load_state(state_path)
    repos_state = state.setdefault("repos", {})
    batches: list[RepoPollResult] = []
    apply_results: list[RepoApplyResult] = []
    errors: list[str] = []
    for repo in repos:
        repo_state = repos_state.setdefault(repo, {})
        try:
            result = poll_repo(repo, repo_state, polled_at, since=since, gh_call=gh_call)
            merge_handover.put(merge_handover.queue_path(state_path.parent), repo, result.merges)
        except (RuntimeError, ValueError) as error:
            errors.append(f"{repo}: {error}")
            continue
        batches.append(result)
        if apply_fn is not None and result.merges:
            applied = apply_fn(repo, result.merges)
            apply_results.append(applied)
            if applied.prune_exit_code == POSTPONED_EXIT:
                continue
            # why: a postponed cleanup is noted for later; without the cursor every poll would repeat the whole batch
            if applied.prune_exit_code not in (0, DEFERRED_EXIT):
                errors.append(f"{repo}: post-merge prune exited {applied.prune_exit_code}")
                continue
        advance_cursor(repo_state, result.merges)
        for pr in result.merges:
            remember_reported(repo_state, pr)
    if not errors:
        state["last_polled_at"] = polled_at
    save_state(state_path, state)
    return PollReport(polled_at=polled_at, batches=batches, errors=errors), apply_results


def check_status(
    state_path: Path,
    *,
    max_age_seconds: int = STATUS_MAX_AGE_SECONDS,
    now_fn: Callable[[], datetime] = harness_shell.utc_now,
) -> tuple[int, str]:
    if not state_path.exists():
        return 1, f"MERGE WATCHER DOWN: state file missing ({state_path})"
    try:
        state = load_state(state_path)
    except RuntimeError as error:
        return 1, f"MERGE WATCHER DOWN: {error}"
    if state.get(WATCHER_PID) is not None:
        # why: a watcher that GitHub pushes to lives while its process and a listener do, however old its last look is
        if problem := push_problem(state_path, state, now_fn()):
            return 1, f"MERGE WATCHER DOWN: {problem[0]}"
        return 0, f"MERGE WATCHER OK: process {state[WATCHER_PID]} listens"
    raw_polled = state.get("last_polled_at")
    polled_dt = timestamps.parse_lenient(raw_polled) if raw_polled else None
    if polled_dt is None:
        return 1, "MERGE WATCHER DOWN: no poll timestamp recorded"
    age = (now_fn() - polled_dt).total_seconds()
    if age > max_age_seconds:
        return 1, f"MERGE WATCHER DOWN: last polled {raw_polled} ({int(age)}s ago, limit {max_age_seconds}s)"
    return 0, f"MERGE WATCHER OK: last polled {raw_polled} ({int(age)}s ago, limit {max_age_seconds}s)"


def _format_batch_lines(batch: RepoPollResult, applied: RepoApplyResult | None) -> list[str]:
    rising = f" (RISING across 3 polls: {' -> '.join(map(str, batch.queue_history))})" if batch.queue_rising else ""
    lines = [f"REPO {batch.repo}: queue={batch.queue_length}{rising}"]
    if batch.baselined:
        lines.append("  baseline recorded; no merges emitted")
    elif batch.merges:
        lines.append(f"  BATCH {len(batch.merges)} merged PR(s):")
        for pr in batch.merges:
            lines.append(f"    PR #{pr.number} commit={pr.merge_commit} head={pr.head_ref} merged_at={pr.merged_at}")
    else:
        lines.append("  no new merges")
    if applied:
        if applied.main_ci_state:
            lines.append(f"    ci={applied.main_ci_state}")
        for upd in applied.issue_updates:
            lines.append(f"    issue {upd.issue}: {upd.action}")
        if applied.pruned:
            lines.append(f"    prune exit_code={applied.prune_exit_code}")
        for alert in applied.alerts:
            lines.append(f"    ALERT: {alert}")
    return lines


def format_report(report: PollReport, apply_results: Sequence[RepoApplyResult] = ()) -> str:
    applied_by_repo = {item.repo: item for item in apply_results}
    lines = [f"POLL {report.polled_at}"]
    for batch in report.batches:
        lines.extend(_format_batch_lines(batch, applied_by_repo.get(batch.repo)))
    for err in report.errors:
        lines.append(f"ERROR: {err}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Report merged PRs by GitHub push events; --interval polls.")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--state", type=Path, default=None)
    parser.add_argument("--repo", action="append", dest="repos", default=None)
    parser.add_argument("--interval", type=int, default=0, help="Poll at this interval instead of listening.")
    parser.add_argument("--since", default=None)
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--until-merge", action="store_true", help="End after the first report of a merge.")
    parser.add_argument("--max-cycles", type=int, default=0)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--max-age", type=int, default=STATUS_MAX_AGE_SECONDS)
    parser.add_argument("--archive-done-days", type=int, default=0)
    parser.add_argument(
        "--archive-done-interval",
        type=int,
        default=archive_old_project_done.DEFAULT_ARCHIVE_INTERVAL_SECONDS,
    )
    parser.add_argument("--json", action="store_true")
    return parser


def _make_apply_fn(
    args: argparse.Namespace,
    root: Path,
    github: post_merge_prune.PullSource | None,
    processes: list[str] | None,
    issue_gh: GhRunner,
    cmd_runner: CmdRunner | None = None,
) -> ApplyBatch | None:
    if not args.apply:
        return None
    if not (args.once or args.interval):
        merge_push.say(ONLY_QUEUES)
        return None

    def apply(repo: str, prs: Sequence[MergedPull]) -> RepoApplyResult:
        # why: the steps need apps/<repo>/main, which the harness has not, and moving its root can disturb running flows
        if repo == HARNESS_REPO:
            return RepoApplyResult(repo, [], False, 0, alerts=["only queued: its handler does the post-merge steps"])
        shared: Any = {"github": github, "processes": processes, "issue_gh": issue_gh, "cmd_runner": cmd_runner}
        return merge_queue_post_merge.apply_post_merge_batch(root, repo, prs, dry_run=args.dry_run, **shared)

    return apply


def _maybe_archive_done(args: argparse.Namespace, root: Path, now_fn: Callable[[], datetime]) -> None:
    if not args.apply or args.dry_run or args.archive_done_days <= 0:
        return
    archive_note = archive_old_project_done.maybe_archive_stale_done(
        root,
        days=args.archive_done_days,
        interval_seconds=args.archive_done_interval,
        now_fn=now_fn,
    )
    if archive_note and not args.json:
        print(archive_note, flush=True)


def main(
    argv: Sequence[str] | None = None,
    *,
    gh_call: GhRunner = run_gh_args,
    now_fn: Callable[[], datetime] = harness_shell.utc_now,
    sleep_fn: Callable[[float], None] = time.sleep,
    github: post_merge_prune.PullSource | None = None,
    processes: list[str] | None = None,
    issue_gh: GhRunner = project_cards.run_gh,
    cmd_runner: CmdRunner | None = None,
) -> int:
    args = build_parser().parse_args(argv)
    root = args.root.resolve()
    state_path = args.state or default_state_path(root)
    if args.status:
        code, message = check_status(state_path, max_age_seconds=args.max_age, now_fn=now_fn)
        print(message, file=sys.stdout if code == 0 else sys.stderr)
        return code
    repos = tuple(args.repos) if args.repos else DEFAULT_REPOS
    apply_fn = _make_apply_fn(args, root, github, processes, issue_gh, cmd_runner)
    max_cycles = 1 if args.once else args.max_cycles
    cycles = 0
    last_code = 0

    def look() -> merge_push.Look:
        nonlocal last_code
        report, applied = poll_once(
            repos=repos, state_path=state_path, since=args.since, gh_call=gh_call, now_fn=now_fn, apply_fn=apply_fn
        )
        last_code = 2 if report.errors else 0
        if args.json:
            print(json.dumps({"report": asdict(report), "applied": [asdict(a) for a in applied]}, default=str))
        else:
            print(format_report(report, applied), flush=True)
        _maybe_archive_done(args, root, now_fn)
        return merge_push.Look(any(batch.merges for batch in report.batches), bool(report.errors))

    if not (args.once or args.interval):
        settings = merge_push.Settings(repos, state_path, args.until_merge, args.max_cycles, root)
        return merge_push.watch(settings, gh_call, look)
    with contextlib.suppress(KeyboardInterrupt):
        while True:
            merged = look().merged
            if not args.once:
                record_polling(state_path)
            cycles += 1
            if (max_cycles and cycles >= max_cycles) or (merged and args.until_merge):
                break
            sleep_fn(args.interval)
    return last_code


if __name__ == "__main__":
    sys.exit(main())
