from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

RUNS_LEDGER = "flow_runs.jsonl"
ATTEMPT_HEADERS = ("===== LAUNCH ", "===== RESUME ")


def attempt_number(ledger: Path, slug: str, log_path: Path | None) -> int:
    if log_path is not None and log_path.is_file():
        text = log_path.read_text(encoding="utf-8", errors="replace")
        return max(1, sum(text.count(header) for header in ATTEMPT_HEADERS))
    if not ledger.is_file():
        return 1
    rows = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
    return 1 + sum(row.get("slug") == slug for row in rows if isinstance(row, dict))


def run_row(state: dict[str, Any], attempt: int, resuming: bool, pid: int) -> dict[str, Any]:
    steps = state.get("steps") or []
    exit_code = state.get("exit_code")
    return {
        "slug": state.get("slug"),
        "attempt": attempt,
        "pid": pid,
        "start": steps[0].get("start") if steps else None,
        "end": max((step.get("end") or "" for step in steps), default="") or None,
        "exit_code": exit_code,
        "status": state.get("status"),
        "halt_kind": None if exit_code == 0 else state.get("halt_kind") or state.get("status"),
        "reached_stage": any(str(step.get("step", "")).startswith("stage:") for step in steps),
        "resume_of": attempt - 1 if resuming and attempt > 1 else None,
        "pr_url": state.get("pr_url"),
        "calibration_files": state.get("calibration_files") or [],
    }


def record_flow_run(state_dir: Path, state: dict[str, Any], resuming: bool, pid: int | None = None) -> dict[str, Any]:
    ledger = state_dir / RUNS_LEDGER
    log_path = Path(state["log_path"]) if state.get("log_path") else None
    row = run_row(state, attempt_number(ledger, str(state.get("slug")), log_path), resuming, pid or os.getpid())
    state_dir.mkdir(parents=True, exist_ok=True)
    with ledger.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row) + "\n")
    return row
