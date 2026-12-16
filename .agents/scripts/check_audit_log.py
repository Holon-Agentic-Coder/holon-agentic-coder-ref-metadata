#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

import timestamps
from harness_shell import STAMP_FORMAT

REPO = Path(__file__).resolve().parents[2]
AUDITS = REPO / "docs" / "self-improvement-audits.md"
AUDIT_HEADING = re.compile(r"^### (\d{4}-\d{2}-\d{2}T[0-9:]+Z)\b")
NOT_COMPLETED = re.compile(r"\bnot completed\b", re.IGNORECASE)
SUPERSEDED_BY = re.compile(r"\bsuperseded\s+by\s+\S+", re.IGNORECASE)
SUPERSEDE_VERB = re.compile(r"\bsupersed(?:e|es|ed|ing)\b", re.IGNORECASE)
DEFAULT_MERGE_THRESHOLD = 5
TARGET_REPOS = ("Holon-Agentic-Coder/holon-agentic-coder", "Holon-Agentic-Coder/holon-coherence")
PrFetcher = Callable[[str], list[dict[str, Any]]]


def parse_entries(text: str) -> list[tuple[str, int, datetime | None, str]]:
    lines = text.splitlines()
    starts: list[tuple[str, int, datetime | None]] = []
    for line_no, line in enumerate(lines, start=1):
        match = AUDIT_HEADING.match(line)
        if match:
            stamp = match.group(1)
            starts.append((stamp, line_no, timestamps.parse_strict(stamp)))
    entries: list[tuple[str, int, datetime | None, str]] = []
    for index, (stamp, line_no, parsed_time) in enumerate(starts):
        end_line = starts[index + 1][1] - 1 if index + 1 < len(starts) else len(lines)
        entries.append((stamp, line_no, parsed_time, "\n".join(lines[line_no - 1 : end_line])))
    return entries


def _is_superseded_by_newer_entry(
    target_stamp: str,
    target_time: datetime | None,
    entries: Sequence[tuple[str, int, datetime | None, str]],
) -> bool:
    for other_stamp, _, other_time, other_body in entries:
        if other_stamp == target_stamp:
            continue
        if target_time is not None and other_time is not None and other_time <= target_time:
            continue
        if target_stamp in other_body and SUPERSEDE_VERB.search(other_body):
            return True
    return False


def check_audit_log(text: str) -> list[str]:
    entries = parse_entries(text)
    problems: list[str] = []
    for stamp, line_no, parsed_time, body in entries:
        if not NOT_COMPLETED.search(body):
            continue
        if SUPERSEDED_BY.search(body):
            continue
        if _is_superseded_by_newer_entry(stamp, parsed_time, entries):
            continue
        problems.append(
            f"self-improvement-audits.md line {line_no}: entry {stamp} contains 'not completed' "
            "without a 'Superseded by' link or a newer supersede entry"
        )
    return problems


def audit_timestamp_problems(text: str, now: datetime, written_at: list[datetime] | None = None) -> list[str]:
    problems: list[str] = []
    previous = None
    for line_no, line in enumerate(text.splitlines(), 1):
        match = AUDIT_HEADING.match(line)
        if not match:
            continue
        value = timestamps.parse_strict(match.group(1))
        strict = value is None or value >= timestamps.STRICT_FROM
        written = written_at[line_no - 1] if written_at and line_no - 1 < len(written_at) else None
        problems += [
            f"self-improvement-audits.md line {line_no}: {problem}"
            for problem in timestamps.stamp_problems("entry", match.group(1), now, written_at=written, strict=strict)
        ]
        if strict and value and previous and value > previous:
            problems.append(
                f"self-improvement-audits.md line {line_no}: entry {match.group(1)} is newer than the entry above it"
            )
        previous = value or previous
    return problems


def latest_completed_audit_timestamp(text: str) -> datetime | None:
    entries = parse_entries(text)
    completed = [
        parsed_time for _, _, parsed_time, body in entries if parsed_time is not None and not NOT_COMPLETED.search(body)
    ]
    return max(completed) if completed else None


def count_merges_since(
    merged_prs_by_repo: Mapping[str, Sequence[Mapping[str, Any]]],
    since: datetime | None,
) -> int:
    total = 0
    for prs in merged_prs_by_repo.values():
        for pr in prs:
            merged_at = timestamps.parse_strict(pr.get("mergedAt"))
            if merged_at is None:
                continue
            if since is None or merged_at > since:
                total += 1
    return total


def audit_due_problems(
    text: str,
    merged_prs_by_repo: Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    session_started_at: datetime | None = None,
    merge_threshold: int = DEFAULT_MERGE_THRESHOLD,
) -> tuple[str, list[str]]:
    latest = latest_completed_audit_timestamp(text)
    if latest is None:
        msg = "self-improvement audit due (no completed audit entry logged)"
        return msg, [msg]
    latest_str = latest.strftime(STAMP_FORMAT)
    if session_started_at is not None and latest < session_started_at:
        msg = (
            f"self-improvement audit due (session start {session_started_at.strftime(STAMP_FORMAT)} "
            f"> last audit {latest_str})"
        )
        return msg, [msg]
    merges = count_merges_since(merged_prs_by_repo, latest)
    if merges >= merge_threshold:
        msg = f"self-improvement audit due ({merges} merges since the last audit {latest_str})"
        return msg, [msg]
    return f"{merges} of {merge_threshold} merges since the last audit ({latest_str})", []


def fetch_merged_prs(repo: str) -> list[dict[str, Any]]:
    done = subprocess.run(
        [
            "gh",
            "pr",
            "list",
            "--repo",
            repo,
            "--state",
            "merged",
            "--base",
            "main",
            "--limit",
            "50",
            "--json",
            "number,mergedAt",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    if done.returncode != 0:
        raise RuntimeError(f"gh pr list failed for {repo}: {done.stderr.strip()}")
    data = json.loads(done.stdout or "[]")
    return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []


def main(argv: Sequence[str] | None = None, *, pr_fetcher: PrFetcher = fetch_merged_prs) -> int:
    parser = argparse.ArgumentParser(description="Validate self-improvement audit log and trigger thresholds.")
    parser.add_argument("path", nargs="?", type=Path, default=AUDITS)
    parser.add_argument(
        "--check-due", action="store_true", help="Exit 1 when a session-start or fifth-merge audit is due."
    )
    parser.add_argument(
        "--session-start", default=None, help="ISO UTC session start timestamp to enforce session-start audit."
    )
    parser.add_argument("--threshold", type=int, default=DEFAULT_MERGE_THRESHOLD)
    parser.add_argument("--no-gh", action="store_true", help="Skip querying GitHub PRs when checking due status.")
    args = parser.parse_args(list(argv) if argv is not None else None)

    text = args.path.read_text(encoding="utf-8")
    in_repo = args.path.resolve() == AUDITS.resolve() and not timestamps.is_shallow(REPO)
    written = timestamps.blame_times(REPO, "docs/self-improvement-audits.md") if in_repo else None
    problems = check_audit_log(text) + audit_timestamp_problems(text, timestamps.utc_now(), written)
    if args.check_due:
        session_dt = timestamps.parse_strict(args.session_start) if args.session_start else None
        if args.session_start and session_dt is None:
            problems.append(f"invalid --session-start timestamp: {args.session_start!r}")
        else:
            merged = {} if args.no_gh else {repo: pr_fetcher(repo) for repo in TARGET_REPOS}
            status_line, due_errors = audit_due_problems(
                text, merged, session_started_at=session_dt, merge_threshold=args.threshold
            )
            print(status_line)
            problems += due_errors
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
