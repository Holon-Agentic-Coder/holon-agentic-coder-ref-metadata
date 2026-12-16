from __future__ import annotations

import argparse
import socket
import sys
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

import project_cards

IN_PROGRESS_STATUS = "In progress"
IN_REVIEW_STATUS = "In review"
BLOCKED_STATUS = "Blocked"
DEFAULT_LEASE_HOURS = 12


def _card_snapshot(gh: project_cards.GhRunner, issue: str) -> project_cards.IssueSnapshot | None:
    snapshot = project_cards.issue_snapshot(gh, project_cards.parse_issue_ref(issue))
    return snapshot if snapshot is not None and project_cards.PROJECT_ID in snapshot.items else None


def lease_deadline(now: datetime, hours: int = DEFAULT_LEASE_HOURS) -> str:
    return (now.astimezone(UTC) + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def claim_card(gh: project_cards.GhRunner, issue: str, host: str, lease_until: str) -> bool:
    snapshot = _card_snapshot(gh, issue)
    if snapshot is None:
        return False
    item_id = snapshot.items[project_cards.PROJECT_ID]
    project_cards.set_select_field(gh, item_id, project_cards.STATUS_FIELD, IN_PROGRESS_STATUS)
    project_cards.set_text_field(gh, item_id, project_cards.HOST_FIELD, host)
    project_cards.set_text_field(gh, item_id, project_cards.LEASE_FIELD, lease_until)
    return True


def mark_in_review(gh: project_cards.GhRunner, issue: str) -> bool:
    snapshot = _card_snapshot(gh, issue)
    if snapshot is None:
        return False
    item_id = snapshot.items[project_cards.PROJECT_ID]
    project_cards.set_select_field(gh, item_id, project_cards.STATUS_FIELD, IN_REVIEW_STATUS)
    project_cards.clear_fields(gh, item_id, (project_cards.HOST_FIELD, project_cards.LEASE_FIELD))
    return True


def mark_blocked(gh: project_cards.GhRunner, issue: str, reason: str) -> bool:
    snapshot = _card_snapshot(gh, issue)
    if snapshot is None:
        return False
    item_id = snapshot.items[project_cards.PROJECT_ID]
    project_cards.set_select_field(gh, item_id, project_cards.STATUS_FIELD, BLOCKED_STATUS)
    project_cards.clear_fields(gh, item_id, (project_cards.HOST_FIELD, project_cards.LEASE_FIELD))
    project_cards.comment_on_issue(gh, snapshot.ref, f"Flow halted; card moved to Blocked: {reason}")
    return True


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Move a Project #2 card through the flow lifecycle.")
    parser.add_argument("action", choices=("claim", "review", "block"))
    parser.add_argument("issue", help="repo#N")
    parser.add_argument("--host", default=socket.gethostname())
    parser.add_argument("--lease-hours", type=int, default=DEFAULT_LEASE_HOURS)
    parser.add_argument("--reason", default="halted")
    return parser


def main(argv: Sequence[str] | None = None, *, gh: project_cards.GhRunner = project_cards.run_gh) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    if args.action == "claim":
        moved = claim_card(gh, args.issue, args.host, lease_deadline(datetime.now(UTC), args.lease_hours))
    elif args.action == "review":
        moved = mark_in_review(gh, args.issue)
    else:
        moved = mark_blocked(gh, args.issue, args.reason)
    print(f"{args.issue}: {args.action} {'done' if moved else 'skipped (no Project #2 card)'}")
    return 0 if moved else 1


if __name__ == "__main__":
    sys.exit(main())
