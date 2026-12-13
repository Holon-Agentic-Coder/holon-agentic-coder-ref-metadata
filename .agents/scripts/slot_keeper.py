#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any

import harness_bootstrap
import flow_gates
from harness_shell import utc_now
from slot_keeper_holds import (
    bean_status,
    branch_matches_slug,
    checkpoint_path,
    disk_parked_holders,
    entry_slug,
    first_overlap,
    flow_argv,
    flow_files,
    flow_log_path,
    fulfilled_reason,
    hold_reason,
    intent_failure,
    live_holders,
    matching_own_prs,
    open_blocker,
    ordered,
    origin_main_has_slug,
    parked_holders,
    paths_overlap,
    plan_touch_set,
    pull_request_holders,
    quota_resume_after,
    repo_matches,
    scope_of,
    slug_of,
    target_repo,
    touch_set_in_plan,
)
from slot_keeper_queue import (
    CLOSED_BEAN_STATUSES,
    DEFAULT_AGENT,
    DEFAULT_CAP,
    DEFAULT_TARGET_WORKTREE,
    DEFAULT_TIER,
    FLOW_SCRIPT,
    FLOW_SCRIPT_PATH,
    HEARTBEAT_LIMIT_SECONDS,
    OPTIONS_WITH_VALUE,
    STAMP_FORMAT,
    TOUCH_SET_HEADING,
    Entry,
    Environment,
    Holder,
    MergedPrHeads,
    OpenPrFiles,
    OpenPrHeads,
    PassResult,
    append_log,
    check_heartbeat,
    default_model,
    flow_fallback,
    flow_key,
    heartbeat_problem,
    last_pass_time,
    live_flow_keys,
    parse_queue,
    read_queue,
    stamp,
    write_queue,
)
from slot_keeper_wake import mark_wake_resumed, stale_wake_resume_entries

HARNESS_ROOT = harness_bootstrap.ROOT

__all__ = [
    "CLOSED_BEAN_STATUSES", "DEFAULT_AGENT", "DEFAULT_CAP", "DEFAULT_REPOS", "DEFAULT_TARGET_WORKTREE",
    "DEFAULT_TIER", "Entry", "Environment", "FLOW_SCRIPT", "FLOW_SCRIPT_PATH", "HEARTBEAT_LIMIT_SECONDS",
    "Holder", "MergedPrHeads", "OPTIONS_WITH_VALUE", "OpenPrHeads", "PassResult", "STAMP_FORMAT",
    "TOUCH_SET_HEADING", "TRIGGER_POLL_SECONDS", "append_log", "bean_status", "branch_matches_slug",
    "build_parser", "check_heartbeat", "checkpoint_path", "default_model", "disk_parked_holders",
    "entry_slug", "fetch_merged_pr_heads", "fetch_open_pr_files", "fetch_open_pr_heads", "first_overlap",
    "flow_argv", "flow_files", "flow_finished_since", "flow_key", "flow_log_path", "fulfilled_reason",
    "heartbeat_problem", "hold_reason", "intent_failure", "last_pass_time", "launch_detached",
    "list_process_lines", "live_flow_keys", "live_holders", "loop_forever", "main", "matching_own_prs",
    "open_blocker", "ordered", "origin_main_has_slug", "parked_holders", "parse_queue", "pass_once",
    "paths_overlap", "plan_touch_set", "pull_request_holders", "quota_resume_after", "read_queue",
    "repo_matches", "run_pass", "scope_of", "slug_of", "stamp", "state_snapshot", "target_repo",
    "touch_set_in_plan", "write_queue",
]


DEFAULT_REPOS = ("Holon-Agentic-Coder/holon-agentic-coder", "Holon-Agentic-Coder/holon-coherence")
TRIGGER_POLL_SECONDS = 5


def _with_wake_resumes(
    environment: Environment,
    active: list[Entry],
    live_keys: set[str],
    pr_heads: OpenPrHeads,
    pr_files: OpenPrFiles,
    merged_heads: MergedPrHeads,
) -> tuple[list[Entry], dict[str, tuple[str, int]]]:
    state_dir = environment.root / ".subagent"
    wake_map = stale_wake_resume_entries(
        environment.root, state_dir, live_keys, environment.now(), pr_heads=pr_heads, pr_files=pr_files
    )
    if not wake_map:
        return active, {}
    existing_paths = {entry.intent_path for entry in active}
    wake_entries = [
        entry
        for intent, (entry, _pid) in wake_map.items()
        if intent not in existing_paths and not fulfilled_reason(environment.root, entry, merged_heads)
    ]
    live_wake = {entry.intent_path for entry in wake_entries}
    wake_pids = {
        entry.intent_path: (entry_slug(environment.root, entry), pid)
        for intent, (entry, pid) in wake_map.items()
        if intent in live_wake
    }
    return [*wake_entries, *active], wake_pids


def run_pass(environment: Environment, entries: list[Entry]) -> tuple[PassResult, list[Entry]]:
    live_keys = live_flow_keys(environment.process_lines())
    result = PassResult(stamp(environment.now()), len(live_keys), environment.cap)
    pr_files = environment.open_pr_files()
    pr_heads = environment.open_pr_heads() if environment.open_pr_heads else {}
    merged_heads = environment.merged_pr_heads() if environment.merged_pr_heads else {}
    active: list[Entry] = []
    for entry in ordered(entries):
        dropped = fulfilled_reason(environment.root, entry, merged_heads)
        if dropped:
            result.dropped.append((entry.bean, dropped))
            continue
        active.append(entry)
    work_list, wake_pids = _with_wake_resumes(environment, active, live_keys, pr_heads, pr_files, merged_heads)
    reserved = live_holders(environment, live_keys)
    parked = parked_holders(environment, active, live_keys)
    remaining: list[Entry] = []
    launched_count = 0
    resolved_model = environment.model
    for entry in work_list:
        is_wake = entry.intent_path in wake_pids
        own_parked = [holder for held_entry, holder in parked if held_entry is not entry]
        disk_parked, chain_head = disk_parked_holders(environment, entry, live_keys, pr_heads, merged_heads)
        own_prs = matching_own_prs(entry, entry_slug(environment.root, entry), pr_heads, environment.root)
        pr_holders = pull_request_holders(pr_files, entry, own_prs=own_prs, root=environment.root)
        reason = hold_reason(
            environment, entry, live_keys, launched_count, [*reserved, *own_parked, *disk_parked], pr_holders
        )
        if reason:
            if "disk-parked:" in reason and chain_head:
                reason = f"{reason} ({chain_head})"
                print(f"{entry.bean}: {reason}", file=sys.stderr)
            result.held.append((entry.bean, reason))
            if not is_wake:
                remaining.append(entry)
            continue
        if resolved_model is None:
            resolved_model = default_model(environment.agent)
        own_pr = own_prs[-1] if own_prs else None
        argv = flow_argv(environment, entry, own_pr=own_pr, model=resolved_model)
        environment.launch(argv, environment.root, flow_log_path(environment, entry))
        if is_wake:
            slug_name, dead_pid = wake_pids[entry.intent_path]
            mark_wake_resumed(environment.root / ".subagent", slug_name, dead_pid, environment.now())
        launched_count += 1
        result.launched.append(entry.bean)
        reserved.append(
            Holder(f"launched:{entry.bean}", frozenset(flow_files(environment.root, Path(entry.intent_path))))
        )
    return result, remaining


def launch_detached(argv: list[str], cwd: Path, log_path: Path) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("ab") as log:
        subprocess.Popen(
            argv,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            env=os.environ.copy(),
        )


def list_process_lines() -> list[str]:
    output = subprocess.run(["ps", "-axo", "command"], capture_output=True, text=True, check=False)
    return output.stdout.splitlines()


def _gh_pr_list(repo: str, state: str, fields: str) -> list[dict[str, Any]]:
    output = subprocess.run(
        ["gh", "pr", "list", "--repo", repo, "--state", state, "--limit", "100", "--json", fields],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    if output.returncode != 0:
        raise RuntimeError(f"gh pr list failed for {repo}: {output.stderr.strip()}")
    return list(json.loads(output.stdout or "[]"))


def fetch_open_pr_files() -> dict[str, dict[int, list[str]]]:
    return {
        repo: {
            pr["number"]: [item["path"] for item in pr.get("files", [])]
            for pr in _gh_pr_list(repo, "open", "number,files")
        }
        for repo in DEFAULT_REPOS
    }


def fetch_open_pr_heads() -> dict[str, dict[int, str]]:
    return {
        repo: {pr["number"]: str(pr.get("headRefName") or "") for pr in _gh_pr_list(repo, "open", "number,headRefName")}
        for repo in DEFAULT_REPOS
    }


def fetch_merged_pr_heads() -> dict[str, list[str]]:
    return {
        repo: [
            str(pr.get("headRefName") or "")
            for pr in _gh_pr_list(repo, "merged", "headRefName,baseRefName")
            if (pr.get("baseRefName") or "main") == "main"
        ]
        for repo in DEFAULT_REPOS
    }


def pass_once(environment: Environment, queue_path: Path, log_path: Path, dry_run: bool = False) -> PassResult:
    entries = read_queue(queue_path)
    try:
        result, remaining = run_pass(environment, entries)
    except RuntimeError as failure:
        result = PassResult(stamp(environment.now()), 0, environment.cap, held=[("all", f"check:{failure}")])
        append_log(log_path, result.log_line())
        return result
    if not dry_run:
        write_queue(queue_path, remaining)
    append_log(log_path, result.log_line())
    return result


def state_snapshot(state_dir: Path) -> dict[str, float]:
    return (
        {path.name: path.stat().st_mtime for path in state_dir.glob("flow_*_state.json")} if state_dir.exists() else {}
    )


def flow_finished_since(previous: dict[str, float], state_dir: Path) -> tuple[bool, dict[str, float]]:
    current = state_snapshot(state_dir)
    return current != previous, current


def loop_forever(
    run_one_pass: Callable[[], object],
    state_dir: Path,
    interval_seconds: int,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    max_ticks: int | None = None,
) -> None:
    snapshot = state_snapshot(state_dir)
    next_due = clock()
    ticks = 0
    while max_ticks is None or ticks < max_ticks:
        finished, snapshot = flow_finished_since(snapshot, state_dir)
        if finished or clock() >= next_due:
            try:
                run_one_pass()
            except Exception:  # noqa: BLE001
                # why: a bad queue file or a flaky gh read must not kill the keeper loop
                traceback.print_exc()
            next_due = clock() + interval_seconds
        ticks += 1
        sleep(TRIGGER_POLL_SECONDS)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="One slot-keeper pass: refill flow slots from the queue file.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--queue", type=Path, default=None)
    parser.add_argument("--log", type=Path, default=None)
    parser.add_argument("--cap", type=int, default=DEFAULT_CAP)
    parser.add_argument("--agent", default=DEFAULT_AGENT)
    parser.add_argument("--model", default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--check-heartbeat", action="store_true")
    parser.add_argument("--loop-seconds", type=int, default=0)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = args.root.resolve()
    queue_path = args.queue or root / "todo" / "slot-queue.json"
    log_path = args.log or root / "todo" / "slot-keeper.log"
    if args.check_heartbeat:
        return check_heartbeat(log_path, log_path.with_name("slot-keeper-alerts.log"), utc_now())
    if not args.dry_run and (runner_err := flow_gates.non_default_runner_refusal(args.agent, model=args.model)):
        print(runner_err, file=sys.stderr)
        return 2
    resolved_model = flow_fallback.resolve_model_arg(args.agent, args.model)
    if resolved_model is None:
        print(f"could not resolve {DEFAULT_TIER} tier model for agent {args.agent!r}", file=sys.stderr)
        return 2
    environment = Environment(
        root=root,
        process_lines=list_process_lines,
        open_pr_files=fetch_open_pr_files,
        launch=(lambda *_: None) if args.dry_run else launch_detached,
        now=utc_now,
        agent=args.agent,
        model=resolved_model,
        cap=args.cap,
        open_pr_heads=fetch_open_pr_heads,
        merged_pr_heads=fetch_merged_pr_heads,
    )
    run_one_pass = lambda: pass_once(environment, queue_path, log_path, args.dry_run)  # noqa: E731
    if args.loop_seconds:
        loop_forever(run_one_pass, root / ".subagent", args.loop_seconds)
        return 0
    run_one_pass()
    return 0


if __name__ == "__main__":
    sys.exit(main())
