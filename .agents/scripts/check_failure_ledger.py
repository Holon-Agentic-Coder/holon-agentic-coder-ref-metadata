#!/usr/bin/env python3
import argparse
import json
import re
import subprocess
import sys
from collections.abc import Sequence
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import independent_check
import timestamps

LEDGER = Path(__file__).resolve().parents[1] / "ledger" / "coordinator-failures.jsonl"
FLOW_RUNS = Path(__file__).resolve().parents[2] / ".subagent" / "flow_runs.jsonl"
COVERAGE_SINCE = "2026-12-13T16:00:00Z"
NON_FAILURE_STATUSES = independent_check.FINISHED_STATUSES | {"parked_quota"}
NON_FAILURE_HALT_KINDS = frozenset({"quota", "parked_quota"})
REQUIRED = ("id", "created_at", "session_date", "category", "failure", "my_part", "cost", "rule", "refs")
CATEGORIES = {
    "brief",
    "readiness-check",
    "overlap-scheduling",
    "intent-scope",
    "measurement",
    "conflict-handling",
    "bookkeeping",
    "verification",
    "post-merge",
    "resume-checkpoint",
    "wall-clock",
    "git-safety",
}
# why: holon-agentic-coder-ref-metadata#235; row 38 reuses CF-0028, committed before the duplicate-id check
# why: existed, and the append-only ledger cannot be renumbered
KNOWN_LEGACY_DUPLICATES = {(38, "CF-0028")}


def ledger_number(cf_id: object) -> int:
    match = re.fullmatch(r"CF-(\d{4})", str(cf_id))
    return int(match.group(1)) if match else 0


def check_lines(
    lines: Sequence[str], written_at: Sequence[datetime] | None = None, now: datetime | None = None
) -> list[str]:
    errors = []
    now = now or timestamps.utc_now()
    previous = None
    highest = 0
    seen: set[str] = set()
    for n, line in enumerate(lines, 1):
        obj, row_errors = _parse_row(n, line)
        errors += row_errors
        if obj is None:
            continue
        id_errors, highest = _sequence_problems(n, obj["id"], seen, highest)
        errors += id_errors + _field_problems(n, obj)
        written = written_at[n - 1] if written_at and n - 1 < len(written_at) else None
        errors += timestamps.stamp_problems(f"line {n} created_at", obj["created_at"], now, written_at=written)
        stamp = timestamps.parse_strict(obj["created_at"])
        if stamp and previous and stamp < previous:
            errors.append(
                f"line {n}: created_at {obj['created_at']} precedes the previous row "
                f"(ledger must be ordered; {timestamps.STAMP_HELPER})"
            )
        previous = stamp or previous
    return errors


def _parse_row(n: int, line: str) -> tuple[dict | None, list[str]]:
    try:
        obj = json.loads(line)
    except ValueError:
        return None, [f"line {n}: invalid JSON"]
    missing = [k for k in REQUIRED if k not in obj]
    if missing:
        return None, [f"line {n}: missing {missing}"]
    return obj, []


def _sequence_problems(n: int, cf_id: str, seen: set[str], highest: int) -> tuple[list[str], int]:
    if (n, cf_id) in KNOWN_LEGACY_DUPLICATES:
        return [], highest
    number = ledger_number(cf_id)
    errors = []
    if cf_id in seen:
        errors.append(f"line {n}: duplicate id {cf_id}")
    elif number != highest + 1:
        errors.append(f"line {n}: id {cf_id} not sequential (expected CF-{highest + 1:04d})")
    seen.add(cf_id)
    return errors, max(highest, number)


def _field_problems(n: int, obj: dict) -> list[str]:
    errors = []
    if obj["category"] not in CATEGORIES:
        errors.append(f"line {n}: bad category {obj['category']}")
    if not isinstance(obj["refs"], list):
        errors.append(f"line {n}: refs must be a list")
    return errors


APPEND_ONLY_MESSAGE = (
    "ledger edits lines present at git HEAD (append-only); "
    "only a created_at that postdates its own commit may be corrected"
)


def is_timestamp_correction(line: str, head_line: str, head_written: datetime | None) -> bool:
    try:
        new, old = json.loads(line), json.loads(head_line)
    except ValueError:
        return False
    if {k: v for k, v in new.items() if k != "created_at"} != {k: v for k, v in old.items() if k != "created_at"}:
        return False
    old_stamp = timestamps.parse_strict(old.get("created_at"))
    return head_written is not None and (old_stamp is None or old_stamp > head_written + timestamps.SKEW)


def check_append_only(
    lines: Sequence[str], head_lines: Sequence[str], head_written: Sequence[datetime] | None = None
) -> list[str]:
    if len(lines) < len(head_lines):
        return ["ledger deletes lines present at git HEAD (append-only)"]
    for n, head_line in enumerate(head_lines):
        if lines[n] == head_line:
            continue
        written = head_written[n] if head_written and n < len(head_written) else None
        if not is_timestamp_correction(lines[n], head_line, written):
            return [APPEND_ONLY_MESSAGE]
    return []


def head_version(path: Path = LEDGER) -> list[str]:
    repo = path.parent
    rel = subprocess.run(
        ["git", "ls-files", "--full-name", path.name], cwd=repo, capture_output=True, text=True
    ).stdout.strip()
    if not rel:
        return []
    out = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=repo, capture_output=True, text=True)
    return out.stdout.splitlines() if out.returncode == 0 else []


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if isinstance(obj, dict):
            rows.append(obj)
    return rows


def _pr_token(pr_url: object) -> str | None:
    match = re.search(r"/pull/(\d+)\b", str(pr_url or ""))
    return match.group(1) if match else None


def row_covers_run(row: dict[str, Any], run: dict[str, Any]) -> bool:
    row_time = timestamps.parse_strict(row.get("created_at"))
    run_end = timestamps.parse_strict(run.get("end"))
    if row_time is not None and run_end is not None and row_time < run_end - timedelta(seconds=60):
        return False
    haystack = " ".join(
        [
            str(row.get("failure") or ""),
            str(row.get("my_part") or ""),
            *(str(item) for item in (row.get("refs") or [])),
        ]
    )
    slug = str(run.get("slug") or "")
    if slug and slug in haystack:
        return True
    pr_num = _pr_token(run.get("pr_url"))
    return bool(pr_num and re.search(rf"(?:#|\b){re.escape(pr_num)}\b", haystack))


def check_halt_coverage(
    runs: Sequence[dict[str, Any]],
    ledger_rows: Sequence[dict[str, Any]],
    *,
    since: str | None = None,
) -> list[str]:
    since_dt = timestamps.parse_strict(since) if since else None
    problems: list[str] = []
    for run in runs:
        status = str(run.get("status") or "")
        halt_kind = str(run.get("halt_kind") or "")
        if status in NON_FAILURE_STATUSES or halt_kind in NON_FAILURE_HALT_KINDS:
            continue
        end_dt = timestamps.parse_strict(run.get("end"))
        if since_dt is not None and end_dt is not None and end_dt < since_dt:
            continue
        if any(row_covers_run(row, run) for row in ledger_rows):
            continue
        slug = run.get("slug") or "<unknown>"
        problems.append(
            f"uncovered flow halt/park: {slug} (status={status}, ended={run.get('end')}) "
            "has no matching row in coordinator-failures.jsonl"
        )
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate coordinator failure ledger and halt coverage.")
    parser.add_argument("--check-coverage", action="store_true", help="Require ledger rows for flow_runs.jsonl halts.")
    parser.add_argument("--since", default=COVERAGE_SINCE, help="ISO UTC lower bound for flow_runs coverage checks.")
    args = parser.parse_args(list(argv) if argv is not None else None)

    lines = [x for x in LEDGER.read_text().splitlines() if x.strip()]
    repo = LEDGER.parents[2]
    rel = str(LEDGER.relative_to(repo))
    shallow = timestamps.is_shallow(repo)
    written = None if shallow else timestamps.blame_times(repo, rel)
    head_written = None if shallow else timestamps.blame_times(repo, rel, "HEAD")
    errors = check_lines(lines, written) + check_append_only(lines, head_version(), head_written)
    if args.check_coverage or FLOW_RUNS.is_file():
        errors += check_halt_coverage(load_jsonl(FLOW_RUNS), load_jsonl(LEDGER), since=args.since)
    for e in errors:
        print(e, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
