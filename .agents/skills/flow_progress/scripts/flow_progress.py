#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import project_cards as project_board
from flow_progress_cells import _derive_live_runner, _derive_notes
from flow_progress_github import fetch_closed_prs, fetch_open_prs, make_pr_state_lookup
from flow_progress_intents import scan_intents
from flow_progress_limits import mark_limits
from flow_progress_live import match_live_flows
from flow_progress_merge_ready import _calibration_added, is_merge_ready, summarize_checks
from flow_progress_models import (
    CLOSED_STAGE,
    DEFAULT_PROJECT_ID,
    MERGED_STAGE,
    InFlightRow,
    IntentMapping,
    LiveFlowTree,
    ProcessInfo,
    ProjectCard,
    PullRequestInfo,
    RepoTarget,
    WorktreeFlow,
)
from flow_progress_pr_match import _match_pr_for_unit
from flow_progress_processes import scan_processes
from flow_progress_project import fetch_project_cards, normalize_issue_num, parse_project_item
from flow_progress_render import _merge_dot, render_markdown_table
from flow_progress_rows import build_in_flight_rows
from flow_progress_stages import _derive_stage
from flow_progress_timing import (
    branch_started,
    derive_stage_started,
    earliest_of,
    format_duration,
    ledger_first_created,
    parse_iso,
)
from flow_progress_worktrees import discover_repos, scan_worktrees

__all__ = [
    "CLOSED_STAGE",
    "DEFAULT_PROJECT_ID",
    "InFlightRow",
    "IntentMapping",
    "LiveFlowTree",
    "MERGED_STAGE",
    "ProcessInfo",
    "ProjectCard",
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
    "fetch_project_cards",
    "format_duration",
    "is_merge_ready",
    "ledger_first_created",
    "main",
    "match_live_flows",
    "normalize_issue_num",
    "parse_iso",
    "parse_project_item",
    "render_markdown_table",
    "scan_intents",
    "scan_worktrees",
    "subprocess",
    "summarize_checks",
]


def collect_progress(
    repo_root: Path,
    *,
    project_id: str = DEFAULT_PROJECT_ID,
    project_cards: list[ProjectCard] | None = None,
    no_gh: bool = False,
    no_ps: bool = False,
) -> list[InFlightRow]:
    resolved_root = repo_root.resolve()
    intents = scan_intents(resolved_root / "todo")
    repos = discover_repos(resolved_root)
    cards = (
        project_cards if project_cards is not None else fetch_project_cards(repos, project_id=project_id, no_gh=no_gh)
    )
    worktrees = scan_worktrees(repos)
    prs = fetch_open_prs(repos, no_gh=no_gh)
    processes = scan_processes(no_ps=no_ps)
    live_by_key = match_live_flows(processes, worktrees, intents)
    rows = build_in_flight_rows(
        cards,
        intents,
        worktrees,
        prs,
        live_by_key,
        pr_state=None if no_gh else make_pr_state_lookup(repos),
        closed_prs=fetch_closed_prs(repos, no_gh=no_gh),
    )
    if not no_gh:
        mark_limits(rows, project_board.run_gh, resolved_root / "todo", datetime.now(UTC))
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Show live progress of all in-flight Holon flows.")
    parser.add_argument(
        "--repo-root",
        default=str(Path(__file__).resolve().parents[4]),
        help="Path to the harness repository root.",
    )
    parser.add_argument(
        "--project-id",
        default=DEFAULT_PROJECT_ID,
        help="GitHub Project V2 node ID for active flow cards.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit structured JSON array instead of a Markdown table.",
    )
    parser.add_argument(
        "--no-gh",
        action="store_true",
        help="Skip querying GitHub Project #2 and PRs via gh CLI.",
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
    rows = collect_progress(
        repo_root,
        project_id=args.project_id,
        no_gh=args.no_gh,
        no_ps=args.no_ps,
    )

    if args.json:
        print(json.dumps([r.as_dict() for r in rows], indent=2))
    else:
        print(render_markdown_table(rows, wide=args.wide))
    return 0


if __name__ == "__main__":
    sys.exit(main())
