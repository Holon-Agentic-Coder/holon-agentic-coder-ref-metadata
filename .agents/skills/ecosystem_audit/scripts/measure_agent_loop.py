from __future__ import annotations

import json
import statistics
import subprocess
import tempfile
from collections import Counter
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

EXPECTED_LEDGER_STORES = frozenset({"intents.jsonl", "plans.jsonl", "executions.jsonl"})
_GUARDRAIL_KEYWORDS = ("module_budgets.json", ".github/workflows/", "scripts/check_")
BENCHMARK_PROJECT = Path("apps/sandbox-executor")
BENCHMARK_ENTRYPOINT = BENCHMARK_PROJECT / "src" / "sandbox_executor" / "benchmark" / "__main__.py"
BENCHMARK_TIMEOUT_SECONDS = 300
PASS_AT_ONE_METRIC = "held_out_pass_at_1"
BenchmarkRunner = Callable[[Path, str, Path], "str | None"]


def _parse_iso_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


def _read_jsonl(path: Path) -> tuple[list[dict[str, Any]], int]:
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


def _median_or_none(values: list[float]) -> float | None:
    if not values:
        return None
    return round(float(statistics.median(values)), 3)


def _mean_or_none(values: list[float]) -> float | None:
    if not values:
        return None
    return round(float(statistics.fmean(values)), 3)


def _count_chronological_violations(rows: list[dict[str, Any]]) -> int:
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


def _collect_execution_rows(ledger_dir: Path, canonical_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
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
            rows, _ = _read_jsonl(frag)
            exec_like = [
                r for r in rows if "action_id" in r or r.get("action_origin") == "calibration" or "outcome" in r
            ]
            ingest(exec_like)
    return [*by_id.values(), *anonymous]


def inspect_holon_knowledge(worktree: Path) -> dict[str, Any]:
    kb_root = worktree / "holon-knowledge"
    if not kb_root.is_dir():
        return {
            "present": False,
            "status": "NOT_MEASURED",
            "reason": "no holon-knowledge directory in repository",
            "pending_fragment_files": None,
            "pending_fragment_rows": None,
            "touch_set_precision_mean": None,
        }

    ledger_dir = kb_root / "ledger"
    store_files = sorted(p.name for p in ledger_dir.glob("*.jsonl")) if ledger_dir.is_dir() else []
    extra_stores = [name for name in store_files if name not in EXPECTED_LEDGER_STORES]
    missing_stores = sorted(EXPECTED_LEDGER_STORES - set(store_files))

    canonical_counts: dict[str, int] = {}
    chronological_violations = 0
    malformed_lines = 0
    canonical_exec_rows: list[dict[str, Any]] = []
    for store_name in sorted(EXPECTED_LEDGER_STORES):
        store_path = ledger_dir / store_name
        if not store_path.is_file():
            canonical_counts[store_name] = 0
            continue
        rows, bad = _read_jsonl(store_path)
        malformed_lines += bad
        canonical_counts[store_name] = len(rows)
        chronological_violations += _count_chronological_violations(rows)
        if store_name == "executions.jsonl":
            canonical_exec_rows = rows

    pending_dir = ledger_dir / "pending"
    pending_files = sorted(pending_dir.rglob("*.jsonl")) if pending_dir.is_dir() else []
    pending_rows = 0
    for pf in pending_files:
        rows, bad = _read_jsonl(pf)
        pending_rows += len(rows)
        malformed_lines += bad

    kb_dir = kb_root / "kb"
    wisdom_dir = kb_root / "wisdom"
    kb_files = sum(1 for p in kb_dir.rglob("*") if p.is_file()) if kb_dir.is_dir() else 0
    wisdom_files = sum(1 for p in wisdom_dir.rglob("*") if p.is_file()) if wisdom_dir.is_dir() else 0

    all_exec_rows = _collect_execution_rows(ledger_dir, canonical_exec_rows)
    calibrations = [r for r in all_exec_rows if r.get("action_origin") == "calibration"]

    ev_errors: list[float] = []
    precisions: list[float] = []
    recalls: list[float] = []
    diff_lines: list[float] = []
    durations: list[float] = []
    tokens: list[float] = []
    bug_drag_runs = 0
    for row in calibrations:
        deltas = row.get("calibration_deltas") or {}
        if isinstance(deltas.get("ev_error"), int | float):
            ev_errors.append(abs(float(deltas["ev_error"])))
        if isinstance(deltas.get("bug_ev_drag"), int | float) and float(deltas["bug_ev_drag"]) > 0:
            bug_drag_runs += 1
        actual = row.get("actual_metrics") or {}
        if isinstance(actual.get("insertions"), int | float) and isinstance(actual.get("deletions"), int | float):
            diff_lines.append(float(actual["insertions"]) + float(actual["deletions"]))
        if isinstance(actual.get("duration_seconds"), int | float):
            durations.append(float(actual["duration_seconds"]))
        if isinstance(actual.get("tokens"), int | float):
            tokens.append(float(actual["tokens"]))
        touch = row.get("touch_set_accuracy") or {}
        if isinstance(touch.get("precision"), int | float):
            precisions.append(float(touch["precision"]))
        if isinstance(touch.get("recall"), int | float):
            recalls.append(float(touch["recall"]))

    non_success = sum(1 for r in all_exec_rows if r.get("outcome") not in (None, "success"))
    return {
        "present": True,
        "canonical_stores": store_files,
        "missing_stores": missing_stores,
        "extra_ledger_stores": extra_stores,
        "canonical_row_counts": canonical_counts,
        "chronological_violations": chronological_violations,
        "malformed_ledger_lines": malformed_lines,
        "pending_fragment_files": len(pending_files),
        "pending_fragment_rows": pending_rows,
        "kb_files": kb_files,
        "wisdom_files": wisdom_files,
        "execution_rows_total": len(all_exec_rows),
        "execution_non_success": non_success,
        "calibration_rows": len(calibrations),
        "ev_error_median": _median_or_none(ev_errors),
        "bug_ev_drag_count": bug_drag_runs,
        "touch_set_precision_mean": _mean_or_none(precisions),
        "touch_set_recall_mean": _mean_or_none(recalls),
        "diff_lines_median": _median_or_none(diff_lines),
        "duration_seconds_median": _median_or_none(durations),
        "tokens_median": _median_or_none(tokens),
    }


def _git_log(git_dir: Path, args: list[str]) -> str:
    res = subprocess.run(
        ["git", "--no-optional-locks", "--git-dir", str(git_dir), "log", *args],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.stdout if res.returncode == 0 else ""


def inspect_git_history(git_dir: Path, commit_sha: str, window: int = 50) -> dict[str, Any]:
    raw = _git_log(git_dir, ["-n", str(window), "--format=__COMMIT__%H\x1f%s", "--numstat", commit_sha])
    commits = 0
    reverts = 0
    guardrail_commits: list[dict[str, str]] = []
    file_touches: Counter[str] = Counter()

    current_sha = ""
    current_subject = ""
    current_files: list[str] = []

    def finalize_commit() -> None:
        if not current_sha:
            return
        if any(any(k in path for k in _GUARDRAIL_KEYWORDS) for path in current_files):
            guardrail_commits.append({"sha": current_sha[:10], "subject": current_subject[:80]})

    for line in raw.splitlines():
        if line.startswith("__COMMIT__"):
            finalize_commit()
            payload = line[len("__COMMIT__") :]
            sha, _, subject = payload.partition("\x1f")
            current_sha = sha
            current_subject = subject
            current_files = []
            commits += 1
            lowered = subject.lower()
            if lowered.startswith("revert ") or lowered.startswith("revert:"):
                reverts += 1
            continue
        parts = line.split("\t")
        if len(parts) == 3 and parts[2]:
            path = parts[2]
            current_files.append(path)
            file_touches[path] += 1

    finalize_commit()
    skip_review_raw = _git_log(git_dir, ["-n", str(window), "--grep=--skip-review", "--format=%h", commit_sha])
    skip_review_commits = [line.strip() for line in skip_review_raw.splitlines() if line.strip()]
    hot_files = [{"path": path, "touches": count} for path, count in file_touches.most_common(10) if count >= 4]
    revert_rate = round(100.0 * reverts / commits, 1) if commits else 0.0
    return {
        "window": window,
        "commits_analyzed": commits,
        "revert_commits": reverts,
        "revert_rate_pct": revert_rate,
        "hot_files": hot_files,
        "guardrail_touch_count": len(guardrail_commits),
        "guardrail_touch_commits": guardrail_commits[:10],
        "skip_review_commit_mentions": len(skip_review_commits),
    }


def inspect_harness_ledger(harness_root: Path | None) -> dict[str, Any]:
    if harness_root is None:
        return {
            "present": False,
            "status": "NOT_MEASURED",
            "reason": "no harness root supplied",
        }
    ledger_path = harness_root / ".agents" / "ledger" / "coordinator-failures.jsonl"
    if not ledger_path.is_file():
        return {
            "present": False,
            "status": "NOT_MEASURED",
            "reason": f"{ledger_path} not found",
        }
    rows, bad_lines = _read_jsonl(ledger_path)
    categories: Counter[str] = Counter()
    for row in rows:
        cat = row.get("category")
        if isinstance(cat, str) and cat:
            categories[cat] += 1
    repeats = {cat: count for cat, count in categories.most_common() if count >= 2}
    repeat_rows = sum(count - 1 for count in categories.values() if count >= 2)
    repeat_rate = round(100.0 * repeat_rows / len(rows), 1) if rows else 0.0
    return {
        "present": True,
        "total_entries": len(rows),
        "malformed_lines": bad_lines,
        "repeat_categories": repeats,
        "repeat_rate_pct": repeat_rate,
    }


def run_held_out_benchmark(worktree: Path, commit_sha: str, report_path: Path) -> str | None:
    command = ["uv", "run", "--frozen", "python", "-m", "sandbox_executor.benchmark"]
    command += ["--commit-sha", commit_sha, "--out", str(report_path)]
    try:
        completed = subprocess.run(
            command,
            cwd=worktree / BENCHMARK_PROJECT,
            capture_output=True,
            text=True,
            timeout=BENCHMARK_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return f"sandbox_executor.benchmark timed out after {BENCHMARK_TIMEOUT_SECONDS}s"
    except OSError as error:
        return f"sandbox_executor.benchmark could not start: {error}"
    if completed.returncode != 0:
        last_line = (completed.stderr or completed.stdout).strip().splitlines()[-1:] or [""]
        return f"sandbox_executor.benchmark exited {completed.returncode}: {last_line[0]}"
    return None


def _not_measured(reason: str) -> dict[str, Any]:
    return {"status": "NOT_MEASURED", "reason": reason}


def _same_commit(report_sha: str, commit_sha: str) -> bool:
    report_sha, commit_sha = report_sha.lower(), commit_sha.lower()
    return bool(report_sha) and (commit_sha.startswith(report_sha) or report_sha.startswith(commit_sha))


def read_pass_at_one_report(report_path: Path, commit_sha: str) -> dict[str, Any]:
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return _not_measured(f"unreadable PassAtOneReport: {error}")
    if not isinstance(report, dict) or report.get("metric") != PASS_AT_ONE_METRIC:
        return _not_measured(f"report is not a {PASS_AT_ONE_METRIC} PassAtOneReport")
    if not _same_commit(str(report.get("commit_sha", "")), commit_sha):
        return _not_measured(f"report commit_sha {report.get('commit_sha')!r} does not match {commit_sha}")
    counts = {key: report.get(key) for key in ("passed", "total")}
    counts_are_integers = all(isinstance(value, int) for value in counts.values())
    if not counts_are_integers or not isinstance(report.get("pass_at_1"), int | float):
        return _not_measured("report lacks integer passed/total or numeric pass_at_1")
    return {
        "status": "MEASURED",
        "commit_sha": report["commit_sha"],
        "pass_at_1": float(report["pass_at_1"]),
        **counts,
        "schema_version": report.get("schema_version"),
    }


def measure_held_out_pass_at_1(
    worktree: Path, commit_sha: str, runner: BenchmarkRunner = run_held_out_benchmark
) -> dict[str, Any]:
    if not (worktree / BENCHMARK_ENTRYPOINT).is_file():
        return _not_measured(f"no sandbox_executor.benchmark entrypoint at {BENCHMARK_ENTRYPOINT.as_posix()}")
    with tempfile.TemporaryDirectory(prefix="held-out-pass-at-1-") as scratch:
        report_path = Path(scratch) / "pass_at_1.json"
        failure = runner(worktree, commit_sha, report_path)
        if failure is not None:
            return _not_measured(failure)
        if not report_path.is_file():
            return _not_measured("sandbox_executor.benchmark wrote no PassAtOneReport")
        return read_pass_at_one_report(report_path, commit_sha)


def measure_agent_loop(
    worktree: Path,
    git_dir: Path,
    commit_sha: str,
    window: int = 50,
    harness_root: Path | None = None,
    benchmark_runner: BenchmarkRunner = run_held_out_benchmark,
) -> dict[str, Any]:
    knowledge = inspect_holon_knowledge(worktree)
    git_history = inspect_git_history(git_dir, commit_sha, window=window)
    harness = inspect_harness_ledger(harness_root)
    held_out = measure_held_out_pass_at_1(worktree, commit_sha, benchmark_runner)

    not_measured: dict[str, str] = {
        "tool_call_failure_rate": "NOT_MEASURED: per-turn tool telemetry not present in checked-in repo ledgers",
        "context_compaction_loss": "NOT_MEASURED: session context compaction logs live outside target git history",
        "test_flakiness_rate": "NOT_MEASURED: read-only audit does not execute multi-seed test suites",
        "patch_to_verdict_latency_seconds": (
            "NOT_MEASURED: CI check timestamps require GitHub API logs outside local git"
        ),
    }
    if not knowledge.get("present") or knowledge.get("tokens_median") is None:
        not_measured["tokens_per_verified_merge"] = (
            "NOT_MEASURED: calibration/execution rows contain tokens=null or no holon-knowledge ledgers"
        )
    if held_out["status"] != "MEASURED":
        not_measured[PASS_AT_ONE_METRIC] = f"NOT_MEASURED: {held_out['reason']}"

    return {
        "knowledge": knowledge,
        "git_history": git_history,
        "harness_failure_ledger": harness,
        "held_out_benchmark": held_out,
        "not_measured": not_measured,
    }
