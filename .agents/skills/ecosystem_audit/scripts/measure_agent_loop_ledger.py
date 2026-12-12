from __future__ import annotations

import json
import statistics
from datetime import datetime
from pathlib import Path
from typing import Any


def _parse_iso_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


def read_jsonl(path: Path) -> tuple[list[dict[str, Any]], int]:
    rows: list[dict[str, Any]] = []
    bad_lines = 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
        except ValueError:
            bad_lines += 1
            continue
        if isinstance(obj, dict):
            rows.append(obj)
        else:
            bad_lines += 1
    return rows, bad_lines


def median_or_none(values: list[float]) -> float | None:
    if not values:
        return None
    return round(float(statistics.median(values)), 3)


def mean_or_none(values: list[float]) -> float | None:
    if not values:
        return None
    return round(float(statistics.fmean(values)), 3)


def count_chronological_violations(rows: list[dict[str, Any]]) -> int:
    violations = 0
    prev: datetime | None = None
    for row in rows:
        ts = _parse_iso_ts(row.get("created_at"))
        if ts is None:
            continue
        if prev is not None and ts < prev:
            violations += 1
        prev = ts
    return violations


def collect_execution_rows(ledger_dir: Path, canonical_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    anonymous: list[dict[str, Any]] = []

    def ingest(items: list[dict[str, Any]]) -> None:
        for row in items:
            action_id = row.get("action_id")
            if isinstance(action_id, str) and action_id:
                by_id[action_id] = row
            else:
                anonymous.append(row)

    ingest(canonical_rows)
    pending_dir = ledger_dir / "pending"
    if pending_dir.is_dir():
        for frag in sorted(pending_dir.rglob("*.jsonl")):
            rows, _ = read_jsonl(frag)
            exec_like = [
                r for r in rows if "action_id" in r or r.get("action_origin") == "calibration" or "outcome" in r
            ]
            ingest(exec_like)
    return [*by_id.values(), *anonymous]


def _is_execution_summary(row: dict[str, Any]) -> bool:
    return row.get("entry_type") == "summary" and "execution_branch" not in row


def _non_negative_count(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    return None


def _ledger_revision(row: dict[str, Any]) -> int:
    revision = _non_negative_count(row.get("ledger_revision"))
    return revision if revision is not None else 1


def _summary_precedence(row: dict[str, Any]) -> tuple[bool, int]:
    return (_non_negative_count(row.get("tool_call_count")) is not None, _ledger_revision(row))


def collect_execution_summaries(ledger_dir: Path, canonical_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = list(canonical_rows)
    pending_dir = ledger_dir / "pending"
    if pending_dir.is_dir():
        for frag in sorted(pending_dir.rglob("*.jsonl")):
            rows.extend(read_jsonl(frag)[0])
    latest_by_execution: dict[str, dict[str, Any]] = {}
    unkeyed: list[dict[str, Any]] = []
    for row in rows:
        if not _is_execution_summary(row):
            continue
        execution_id = row.get("execution_id")
        if not isinstance(execution_id, str) or not execution_id:
            unkeyed.append(row)
            continue
        kept = latest_by_execution.get(execution_id)
        # why: a revised summary row restates its execution, so only the latest row that measured tool calls counts
        if kept is None or _summary_precedence(row) >= _summary_precedence(kept):
            latest_by_execution[execution_id] = row
    return [*latest_by_execution.values(), *unkeyed]


def measure_tool_call_telemetry(
    execution_rows: list[dict[str, Any]], execution_summaries: list[dict[str, Any]]
) -> dict[str, Any]:
    action_rows_with_telemetry = [
        row
        for row in execution_rows
        if row.get("entry_type") != "summary" and _non_negative_count(row.get("tool_call_count")) is not None
    ]
    candidates = [*action_rows_with_telemetry, *execution_summaries]
    calls_total = 0
    failures_total = 0
    measured = 0
    for row in candidates:
        calls = _non_negative_count(row.get("tool_call_count"))
        if calls is None:
            continue
        measured += 1
        calls_total += calls
        failures_total += min(_non_negative_count(row.get("tool_call_failure_count")) or 0, calls)
    return {
        "tool_call_count": calls_total if measured else None,
        "tool_call_failure_count": failures_total if measured else None,
        "tool_call_failure_rate": round(failures_total / calls_total, 4) if calls_total > 0 else None,
        "tool_call_measured_count": measured,
        "tool_call_total_count": len(candidates),
    }
