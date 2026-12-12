#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from bean_progress_beans import parse_frontmatter, scan_beans, scan_intents
from bean_progress_cells import _derive_live_runner, _derive_notes
from bean_progress_github import fetch_closed_prs, fetch_open_prs, make_pr_state_lookup
from bean_progress_live import match_live_flows
from bean_progress_merge_ready import _calibration_added, is_merge_ready, summarize_checks
from bean_progress_models import (
    CLOSED_STAGE,
    MERGED_STAGE,
    InFlightRow,
    IntentMapping,
    LiveFlowTree,
    ProcessInfo,
    PullRequestInfo,
    RepoTarget,
    WorktreeFlow,
)
from bean_progress_pr_match import _match_pr_for_unit
from bean_progress_processes import scan_processes
from bean_progress_render import _merge_dot, render_markdown_table
from bean_progress_rows import build_in_flight_rows
from bean_progress_stages import _derive_stage
from bean_progress_timing import (
    branch_started,
    derive_stage_started,
    earliest_of,
    format_duration,
    ledger_first_created,
    parse_iso,
)
from bean_progress_worktrees import discover_repos, scan_worktrees

__all__ = [
    "CLOSED_STAGE",
    "InFlightRow",
    "IntentMapping",
    "LiveFlowTree",
    "MERGED_STAGE",
    "ProcessInfo",
    "PullRequestInfo",
    "RepoTarget",
    "WorktreeFlow",
    "_calibration_added",
    "_derive_live_runner",
    "_derive_notes",
    "_derive_stage",
    "_match_pr_for_unit",
    "_merge_dot",
    "branch_started",
    "build_in_flight_rows",
    "derive_stage_started",
    "earliest_of",
    "format_duration",
    "is_merge_ready",
    "ledger_first_created",
    "main",
    "match_live_flows",
    "parse_frontmatter",
    "parse_iso",
    "render_markdown_table",
    "scan_beans",
    "scan_worktrees",
    "subprocess",
    "summarize_checks",
]


def collect_progress(
    repo_root: Path,
    beans_dir: Path | None = None,
    *,
    no_gh: bool = False,
    no_ps: bool = False,
) -> list[InFlightRow]:
    resolved_root = repo_root.resolve()
    resolved_beans = (beans_dir or (resolved_root / ".beans")).resolve()

    beans = scan_beans(resolved_beans)
    intents = scan_intents(resolved_root / "todo")
    repos = discover_repos(resolved_root)
    worktrees = scan_worktrees(repos)
    prs = fetch_open_prs(repos, no_gh=no_gh)
    processes = scan_processes(no_ps=no_ps)
    live_by_key = match_live_flows(processes, worktrees, intents)
    return build_in_flight_rows(
        beans,
        intents,
        worktrees,
        prs,
        live_by_key,
        pr_state=None if no_gh else make_pr_state_lookup(repos),
        closed_prs=fetch_closed_prs(repos, no_gh=no_gh),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Show live progress of all in-flight Holon beans.")
    parser.add_argument(
        "--repo-root",
        default=str(Path(__file__).resolve().parents[4]),
        help="Path to the harness repository root.",
    )
    parser.add_argument(
        "--beans-dir",
        default=None,
        help="Explicit directory containing bean markdown files (default: <repo-root>/.beans).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit structured JSON array instead of a Markdown table.",
    )
    parser.add_argument(
        "--no-gh",
        action="store_true",
        help="Skip querying GitHub PRs via gh CLI.",
    )
    parser.add_argument(
        "--no-ps",
        action="store_true",
        help="Skip inspecting live host processes via ps.",
    )
    parser.add_argument(
        "--wide",
        action="store_true",
        help="Render every column in one wide table instead of a compact table plus a detail list",
    )
    args = parser.parse_args(argv)

    repo_root = Path(args.repo_root)
    beans_dir = Path(args.beans_dir) if args.beans_dir else None
    rows = collect_progress(repo_root, beans_dir, no_gh=args.no_gh, no_ps=args.no_ps)

    if args.json:
        print(json.dumps([r.as_dict() for r in rows], indent=2))
    else:
        print(render_markdown_table(rows, wide=args.wide))
    return 0


if __name__ == "__main__":
    sys.exit(main())
