#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import harness_shell
import project_cards
from prioritise_issues_apply import (
    apply_plan,
    close_solved_issue,
    describe_plan,
    plan_order_moves,
    plan_priority_changes,
)
from prioritise_issues_document import generate_triage_document
from prioritise_issues_rank import rank_issues
from prioritise_issues_scan import scan_issues

HARNESS_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_OUTPUT = HARNESS_ROOT / "todo" / "issue-triage-prioritisation.md"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Triage and prioritise open GitHub Issues across the Holon ecosystem.")
    parser.add_argument(
        "--output", type=Path, default=DEFAULT_OUTPUT, help="Matrix output path (git-ignored by default)"
    )
    parser.add_argument("--dry-run", action="store_true", help="Print the matrix instead of writing it")
    parser.add_argument("--apply", action="store_true", help="Write Priority fields and card order to Project #2")
    parser.add_argument("--close", metavar="REPO#N", help="Close a solved or superseded issue (needs --evidence)")
    parser.add_argument("--evidence", default="", help="Concrete evidence for --close")
    return parser


def run_close(args: argparse.Namespace) -> int:
    try:
        print(close_solved_issue(project_cards.run_gh, args.close, args.evidence, args.apply))
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.close:
        return run_close(args)
    issues, stats = scan_issues(project_cards.run_gh)
    ordered = rank_issues(issues)
    document = generate_triage_document(ordered, stats, harness_shell.utc_stamp())
    if args.dry_run:
        print(document)
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(document, encoding="utf-8")
        print(f"Generated triage matrix with {len(ordered)} active issues at: {args.output}")
    priorities = plan_priority_changes(ordered)
    moves = plan_order_moves(ordered)
    if args.apply:
        apply_plan(project_cards.run_gh, priorities, moves)
        print(f"Applied {len(priorities)} priority changes and {len(moves)} order moves to Project #2")
    else:
        print("Dry run of Project #2 changes (pass --apply to write them):")
        print("\n".join(describe_plan(priorities, moves)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
