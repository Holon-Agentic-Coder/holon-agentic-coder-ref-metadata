from __future__ import annotations

import json
import re
import statistics
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_FRACTIONAL_SECONDS_RE = re.compile(r"T\d{2}:\d{2}:\d{2}\.(\d+)")
_INTENT_BRANCH_RE = re.compile(r"(I-[^/]+)")
_INTENT_TEXT_FIELDS = (
    "intent_branch",
    "branch",
    "plan_branch",
    "execution_branch",
    "target",
    "parent_action_id",
    "calibration_report_path",
)


def _ts_step_microseconds(value: str) -> int:
    match = _FRACTIONAL_SECONDS_RE.search(value)
    if not match:
        return 1_000_000
    return 10 ** (6 - min(len(match.group(1)), 6))


def _normalize_utc(ts: datetime) -> datetime:
    return ts.replace(tzinfo=UTC) if ts.tzinfo is None else ts.astimezone(UTC)


def _parse_iso_ts_with_step(value: Any) -> tuple[datetime, int] | None:
    if not isinstance(value, str) or not value:
        return None
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    return _normalize_utc(parsed), _ts_step_microseconds(value)


def _truncate_to_step(ts: datetime, step_us: int) -> datetime:
    if step_us <= 1:
        return ts
    if step_us >= 1_000_000:
        return ts.replace(microsecond=0)
    return ts.replace(microsecond=(ts.microsecond // step_us) * step_us)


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


def _direct_intent_key(row: dict[str, Any]) -> str | None:
    intent_id = row.get("intent_id")
    if isinstance(intent_id, str) and intent_id:
        return intent_id
    row_id = row.get("id")
    if isinstance(row_id, str) and row_id.startswith("I-"):
        return row_id
    for field in _INTENT_TEXT_FIELDS:
        value = row.get(field)
        if not isinstance(value, str) or not value:
            continue
        match = _INTENT_BRANCH_RE.search(value)
        if match:
            return match.group(1)
    return None


def _build_execution_intent_map(rows: list[dict[str, Any]]) -> dict[str, str]:
    exec_to_intent: dict[str, str] = {}
    for row in rows:
        execution_id = row.get("execution_id")
        if not isinstance(execution_id, str) or not execution_id:
            continue
        intent = _direct_intent_key(row)
        if intent is not None:
            exec_to_intent[execution_id] = intent
    return exec_to_intent


def _row_group_key(row: dict[str, Any], exec_to_intent: dict[str, str]) -> str:
    direct = _direct_intent_key(row)
    if direct is not None:
        return direct
    execution_id = row.get("execution_id")
    if isinstance(execution_id, str) and execution_id:
        return exec_to_intent.get(execution_id, execution_id)
    return ""


def count_raw_chronological_violations(rows: list[dict[str, Any]]) -> int:
    violations = 0
    prev: datetime | None = None
    for row in rows:
        parsed = _parse_iso_ts_with_step(row.get("created_at"))
        if parsed is None:
            continue
        ts, _ = parsed
        if prev is not None and ts < prev:
            violations += 1
        prev = ts
    return violations


def count_chronological_violations(rows: list[dict[str, Any]], *, since: datetime | None = None) -> int:
    exec_to_intent = _build_execution_intent_map(rows)
    since_utc = _normalize_utc(since) if since is not None else None
    violations = 0
    prev_by_group: dict[str, tuple[datetime, int]] = {}
    for row in rows:
        parsed = _parse_iso_ts_with_step(row.get("created_at"))
        if parsed is None:
            continue
        ts, step = parsed
        if since_utc is not None and ts < since_utc:
            continue
        group = _row_group_key(row, exec_to_intent)
        prev = prev_by_group.get(group)
        if prev is not None:
            prev_ts, prev_step = prev
            common_step = max(step, prev_step)
            if _truncate_to_step(ts, common_step) < _truncate_to_step(prev_ts, common_step):
                violations += 1
        prev_by_group[group] = (ts, step)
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
