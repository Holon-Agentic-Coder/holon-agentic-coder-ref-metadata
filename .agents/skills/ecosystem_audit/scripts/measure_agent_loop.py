from __future__ import annotations

import subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from flow_log_signals import slot_utilisation_metrics
from gh_ci_verification import measure_ci_verification
from gh_pr_timeline import GhRunner, run_gh
from held_out_benchmark import (
    PASS_AT_ONE_METRIC,
    BenchmarkEntrypoint,
    BenchmarkRunner,
    measure_held_out_pass_at_1,
    run_held_out_benchmark,
)
from measure_agent_loop_knowledge import EXPECTED_LEDGER_STORES as EXPECTED_LEDGER_STORES
from measure_agent_loop_knowledge import inspect_holon_knowledge
from measure_agent_loop_ledger import measure_tool_call_telemetry as measure_tool_call_telemetry
from measure_agent_loop_ledger import read_jsonl
from measure_slice_economics import measure_slice_economics, origin_repo
from orchestrator_tokens import measure_orchestrator_tokens
from slow_improvements import build_slow_improvement_flags, flag_slow_issues

_GUARDRAIL_KEYWORDS = ("module_budgets.json", ".github/workflows/", "scripts/check_")

MIN_TOKEN_SAMPLE_COUNT = 5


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
    skip_review_raw = _git_log(git_dir, ["-n", str(window), "--format=%h%x1f%B%x1e", commit_sha])
    skip_review_commits = [
        record.split("\x1f", 1)[0].strip()
        for record in skip_review_raw.split("\x1e")
        if "\x1f" in record and "--skip-review" in record.split("\x1f", 1)[1]
    ]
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
    rows, bad_lines = read_jsonl(ledger_path)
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


def _ci_not_measured(ci_verification: dict[str, Any]) -> dict[str, str]:
    gaps: dict[str, str] = {}
    fallback = str(ci_verification.get("reason") or "NOT_MEASURED: gh unavailable")
    if not isinstance(ci_verification.get("flake_rate"), int | float):
        gaps["test_flakiness_rate"] = str(ci_verification.get("flake_reason") or fallback)
    if not isinstance(ci_verification.get("patch_to_verdict_seconds_median"), int | float):
        gaps["patch_to_verdict_latency_seconds"] = str(ci_verification.get("latency_reason") or fallback)
    return gaps


def _orchestrator_tokens_for_slice(
    slice_economics: dict[str, Any],
    brain_dir: Path | None,
    window_since: datetime | None,
) -> dict[str, Any]:
    window_prs_raw = (slice_economics.get("pr_timeline") or {}).get("window_prs")
    merged_prs = int(window_prs_raw) if isinstance(window_prs_raw, int) else None
    return measure_orchestrator_tokens(brain_dir=brain_dir, window_since=window_since, merged_prs=merged_prs)


def measure_agent_loop(
    worktree: Path,
    git_dir: Path,
    commit_sha: str,
    window: int = 50,
    harness_root: Path | None = None,
    benchmark_runner: BenchmarkRunner = run_held_out_benchmark,
    benchmark_entrypoint: BenchmarkEntrypoint | None = None,
    window_since: datetime | None = None,
    gh_runner: GhRunner = run_gh,
    slot_cap: int | None = None,
    brain_dir: Path | None = None,
) -> dict[str, Any]:
    knowledge = inspect_holon_knowledge(worktree, window_since=window_since)
    git_history = inspect_git_history(git_dir, commit_sha, window=window)
    harness = inspect_harness_ledger(harness_root)
    held_out = measure_held_out_pass_at_1(worktree, commit_sha, benchmark_runner, benchmark_entrypoint)
    slice_economics = measure_slice_economics(worktree, git_dir, harness_root, window_since=window_since)
    slot_utilisation = slot_utilisation_metrics(harness_root, window_since, cap=slot_cap)
    ci_verification = measure_ci_verification(origin_repo(git_dir), run_limit=window, runner=gh_runner)
    orchestrator_tokens = _orchestrator_tokens_for_slice(slice_economics, brain_dir, window_since)
    has_harness = harness_root is not None and (harness_root / ".subagent").is_dir()
    slow_flags = build_slow_improvement_flags(
        flag_slow_issues(worktree, git_dir, harness_root), [], measured=has_harness
    )

    not_measured: dict[str, str] = {
        "context_compaction_loss": "NOT_MEASURED: session context compaction logs live outside target git history",
        **slice_economics["not_measured"],
        **_ci_not_measured(ci_verification),
    }
    if slot_utilisation.get("status") != "MEASURED":
        not_measured["idle_slot_hours"] = f"NOT_MEASURED: {slot_utilisation.get('reason', 'unavailable')}"
    if not knowledge.get("present") or knowledge.get("tool_call_failure_rate") is None:
        tool_total = int(knowledge.get("tool_call_total_count") or 0)
        tool_measured = int(knowledge.get("tool_call_measured_count") or 0)
        not_measured["tool_call_failure_rate"] = (
            "NOT_MEASURED: per-turn tool telemetry not present in checked-in repo ledgers "
            f"({tool_measured}/{tool_total} execution summary rows carry tool_call_count)"
        )
    tokens_measured = int(knowledge.get("tokens_measured_count") or 0)
    tokens_total = int(knowledge.get("tokens_total_count") or 0)
    if not knowledge.get("present") or knowledge.get("tokens_median") is None:
        not_measured["tokens_per_verified_merge"] = (
            "NOT_MEASURED: calibration/execution rows contain tokens=null or no holon-knowledge ledgers"
        )
    elif tokens_measured < MIN_TOKEN_SAMPLE_COUNT:
        not_measured["tokens_per_verified_merge"] = (
            f"NOT_MEASURED: PARTIAL ({tokens_measured}/{tokens_total} calibration rows measured; "
            f"minimum sample threshold {MIN_TOKEN_SAMPLE_COUNT})"
        )
    if held_out["status"] != "MEASURED":
        not_measured[PASS_AT_ONE_METRIC] = f"NOT_MEASURED: {held_out['reason']}"
    if orchestrator_tokens.get("status") != "MEASURED":
        not_measured["orchestrator_tokens_per_merged_pr"] = (
            f"NOT_MEASURED: {orchestrator_tokens.get('reason', 'unavailable')}"
        )

    return {
        "knowledge": knowledge,
        "git_history": git_history,
        "harness_failure_ledger": harness,
        "held_out_benchmark": held_out,
        "slice_economics": slice_economics,
        "slot_utilisation": slot_utilisation,
        "ci_verification": ci_verification,
        "orchestrator_tokens": orchestrator_tokens,
        "slow_improvement_flags": slow_flags,
        "not_measured": not_measured,
    }
