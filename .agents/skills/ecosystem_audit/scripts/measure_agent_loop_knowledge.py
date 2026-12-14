from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from measure_agent_loop_ledger import (
    collect_execution_rows,
    collect_execution_summaries,
    count_chronological_violations,
    count_raw_chronological_violations,
    mean_or_none,
    measure_tool_call_telemetry,
    median_or_none,
    read_jsonl,
)

EXPECTED_LEDGER_STORES = frozenset({"intents.jsonl", "plans.jsonl", "executions.jsonl"})


def _knowledge_not_measured() -> dict[str, Any]:
    return {
        "present": False,
        "status": "NOT_MEASURED",
        "reason": "no holon-knowledge directory in repository",
        "pending_fragment_files": None,
        "pending_fragment_rows": None,
        "touch_set_precision_mean": None,
    }


@dataclass
class _CanonicalLedgerScan:
    counts: dict[str, int] = field(default_factory=dict)
    chronological_violations: int = 0
    chronological_violations_historical: int = 0
    malformed_lines: int = 0
    execution_rows: list[dict[str, Any]] = field(default_factory=list)


def _scan_canonical_stores(ledger_dir: Path, *, window_since: datetime | None = None) -> _CanonicalLedgerScan:
    scan = _CanonicalLedgerScan()
    for store_name in sorted(EXPECTED_LEDGER_STORES):
        store_path = ledger_dir / store_name
        if not store_path.is_file():
            scan.counts[store_name] = 0
            continue
        rows, bad = read_jsonl(store_path)
        scan.malformed_lines += bad
        scan.counts[store_name] = len(rows)
        scan.chronological_violations += count_chronological_violations(rows, since=window_since)
        scan.chronological_violations_historical += count_raw_chronological_violations(rows)
        if store_name == "executions.jsonl":
            scan.execution_rows = rows
    return scan


def _scan_pending_fragments(ledger_dir: Path) -> tuple[int, int, int]:
    pending_dir = ledger_dir / "pending"
    pending_files = sorted(pending_dir.rglob("*.jsonl")) if pending_dir.is_dir() else []
    pending_rows = 0
    malformed_lines = 0
    for pf in pending_files:
        rows, bad = read_jsonl(pf)
        pending_rows += len(rows)
        malformed_lines += bad
    return len(pending_files), pending_rows, malformed_lines


def _count_files_under(directory: Path) -> int:
    return sum(1 for p in directory.rglob("*") if p.is_file()) if directory.is_dir() else 0


def _is_number(value: Any) -> bool:
    return isinstance(value, int | float)


@dataclass
class _CalibrationSamples:
    ev_errors: list[float] = field(default_factory=list)
    precisions: list[float] = field(default_factory=list)
    recalls: list[float] = field(default_factory=list)
    diff_lines: list[float] = field(default_factory=list)
    durations: list[float] = field(default_factory=list)
    tokens: list[float] = field(default_factory=list)
    bug_drag_runs: int = 0

    def add_deltas(self, deltas: dict[str, Any]) -> None:
        if _is_number(deltas.get("ev_error")):
            self.ev_errors.append(abs(float(deltas["ev_error"])))
        if _is_number(deltas.get("bug_ev_drag")) and float(deltas["bug_ev_drag"]) > 0:
            self.bug_drag_runs += 1

    def add_actual_metrics(self, actual: dict[str, Any]) -> None:
        if _is_number(actual.get("insertions")) and _is_number(actual.get("deletions")):
            self.diff_lines.append(float(actual["insertions"]) + float(actual["deletions"]))
        if _is_number(actual.get("duration_seconds")):
            self.durations.append(float(actual["duration_seconds"]))
        if _is_number(actual.get("tokens")):
            self.tokens.append(float(actual["tokens"]))

    def add_touch_set_accuracy(self, touch: dict[str, Any]) -> None:
        if _is_number(touch.get("precision")):
            self.precisions.append(float(touch["precision"]))
        if _is_number(touch.get("recall")):
            self.recalls.append(float(touch["recall"]))


def _collect_calibration_samples(calibrations: list[dict[str, Any]]) -> _CalibrationSamples:
    samples = _CalibrationSamples()
    for row in calibrations:
        samples.add_deltas(row.get("calibration_deltas") or {})
        samples.add_actual_metrics(row.get("actual_metrics") or {})
        samples.add_touch_set_accuracy(row.get("touch_set_accuracy") or {})
    return samples


def inspect_holon_knowledge(worktree: Path, *, window_since: datetime | None = None) -> dict[str, Any]:
    kb_root = worktree / "holon-knowledge"
    if not kb_root.is_dir():
        return _knowledge_not_measured()

    ledger_dir = kb_root / "ledger"
    store_files = sorted(p.name for p in ledger_dir.glob("*.jsonl")) if ledger_dir.is_dir() else []
    extra_stores = [name for name in store_files if name not in EXPECTED_LEDGER_STORES]
    missing_stores = sorted(EXPECTED_LEDGER_STORES - set(store_files))

    canonical = _scan_canonical_stores(ledger_dir, window_since=window_since)
    pending_file_count, pending_rows, pending_malformed = _scan_pending_fragments(ledger_dir)

    all_exec_rows = collect_execution_rows(ledger_dir, canonical.execution_rows)
    calibrations = [r for r in all_exec_rows if r.get("action_origin") == "calibration"]

    tool_telemetry = measure_tool_call_telemetry(
        all_exec_rows, collect_execution_summaries(ledger_dir, canonical.execution_rows)
    )
    samples = _collect_calibration_samples(calibrations)

    non_success = sum(1 for r in all_exec_rows if r.get("outcome") not in (None, "success"))
    return {
        "present": True,
        "canonical_stores": store_files,
        "missing_stores": missing_stores,
        "extra_ledger_stores": extra_stores,
        "canonical_row_counts": canonical.counts,
        "chronological_violations": canonical.chronological_violations,
        "chronological_violations_historical": canonical.chronological_violations_historical,
        "malformed_ledger_lines": canonical.malformed_lines + pending_malformed,
        "pending_fragment_files": pending_file_count,
        "pending_fragment_rows": pending_rows,
        "kb_files": _count_files_under(kb_root / "kb"),
        "wisdom_files": _count_files_under(kb_root / "wisdom"),
        "execution_rows_total": len(all_exec_rows),
        "execution_non_success": non_success,
        "calibration_rows": len(calibrations),
        "ev_error_median": median_or_none(samples.ev_errors),
        "bug_ev_drag_count": samples.bug_drag_runs,
        "touch_set_precision_mean": mean_or_none(samples.precisions),
        "touch_set_recall_mean": mean_or_none(samples.recalls),
        "diff_lines_median": median_or_none(samples.diff_lines),
        "duration_seconds_median": median_or_none(samples.durations),
        "tokens_median": median_or_none(samples.tokens),
        "tokens_measured_count": len(samples.tokens),
        "tokens_total_count": len(calibrations),
        **tool_telemetry,
    }
