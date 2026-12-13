#!/usr/bin/env python3
from __future__ import annotations

import re
import sys
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import timestamps  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
AUDITS = REPO / ".beans" / "self-improvement-audits.md"
AUDIT_HEADING = re.compile(r"^### (\d{4}-\d{2}-\d{2}T[0-9:]+Z)\b")
NOT_COMPLETED = re.compile(r"\bnot completed\b", re.IGNORECASE)
SUPERSEDED_BY = re.compile(r"\bsuperseded\s+by\s+\S+", re.IGNORECASE)
SUPERSEDE_VERB = re.compile(r"\bsupersed(?:e|es|ed|ing)\b", re.IGNORECASE)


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


def main(argv: Sequence[str] | None = None) -> int:
    path = Path(argv[0]) if argv else AUDITS
    problems = check_audit_log(path.read_text(encoding="utf-8"))
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
