from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ecosystem_audit_aspects import format_num, target_ratchet_cell, tool_call_failure_cell
from ecosystem_audit_scorecard import render_scorecard_section
from held_out_benchmark import held_out_summary
from held_out_history import render_history
from verification_history import format_flake_rate, format_latency_seconds, render_verification_history

LATCH_METRICS: tuple[tuple[str, str, str], ...] = (
    ("src.files_over_350", "codebase.src.files_over_350", "lower"),
    ("src.max_cc", "codebase.src.max_cc", "lower"),
    ("src.shallow_wrappers", "codebase.src.shallow_wrappers", "lower"),
    ("src.return_typed_pct", "codebase.src.return_typed_pct", "higher"),
    ("src.bare_except", "codebase.src.bare_except", "lower"),
    ("src.broad_except", "codebase.src.broad_except", "lower"),
    ("src.silent_except_pass", "codebase.src.silent_except_pass", "lower"),
    ("src.docstrings_total", "codebase.src.docstrings_total", "lower"),
    ("src.other_prose_comments", "codebase.src.other_prose_comments", "lower"),
    ("architecture.import_cycle_count", "codebase.architecture.import_cycle_count", "lower"),
    ("tests.unittest_imports", "codebase.tests.unittest_imports", "lower"),
    ("budgets.over_budget_count", "codebase.budgets.over_budget_count", "lower"),
    ("budgets.orphaned_override_count", "codebase.budgets.orphaned_override_count", "lower"),
    ("agent_loop.knowledge.pending_fragment_files", "agent_loop.knowledge.pending_fragment_files", "lower"),
    ("agent_loop.knowledge.touch_set_precision_mean", "agent_loop.knowledge.touch_set_precision_mean", "higher"),
    ("agent_loop.git_history.revert_commits", "agent_loop.git_history.revert_commits", "lower"),
    ("agent_loop.held_out_benchmark.pass_at_1", "agent_loop.held_out_benchmark.pass_at_1", "higher"),
    (
        "agent_loop.slice_economics.risk_adjusted_ev_per_slot_hour",
        "agent_loop.slice_economics.risk_adjusted_ev_per_slot_hour",
        "higher",
    ),
)


def _get_nested(payload: dict[str, Any], dotted_path: str) -> Any:
    current: Any = payload
    for part in dotted_path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def compare_snapshots(baseline: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    base_by_name = {repo["name"]: repo for repo in baseline.get("repos", []) if isinstance(repo, dict)}
    regressions: list[dict[str, Any]] = []
    improvements: list[dict[str, Any]] = []
    unchanged = 0
    skipped = 0

    for cur_repo in current.get("repos", []):
        name = cur_repo["name"]
        base_repo = base_by_name.get(name)
        if base_repo is None:
            continue
        for key, dotted, direction in LATCH_METRICS:
            old_val = _get_nested(base_repo, dotted)
            new_val = _get_nested(cur_repo, dotted)
            if not isinstance(old_val, int | float) or not isinstance(new_val, int | float):
                skipped += 1
                continue
            diff = float(new_val) - float(old_val)
            if abs(diff) <= 1e-6:
                unchanged += 1
                continue
            is_regression = (diff > 0) if direction == "lower" else (diff < 0)
            entry = {
                "repo": name,
                "metric": key,
                "direction": direction,
                "baseline": old_val,
                "current": new_val,
                "delta": round(float(new_val) - float(old_val), 3),
            }
            if is_regression:
                regressions.append(entry)
            else:
                improvements.append(entry)

    return {
        "regressions": regressions,
        "improvements": improvements,
        "unchanged_count": unchanged,
        "skipped_not_measured": skipped,
    }


def _held_out_cell(repo: dict[str, Any]) -> str:
    return held_out_summary(repo["agent_loop"].get("held_out_benchmark", {}))


def _flake_rate_cell(repo: dict[str, Any]) -> str:
    ci = repo["agent_loop"].get("ci_verification") or {}
    return format_flake_rate(ci.get("flake_rate"), ci.get("flaky_runs"), ci.get("total_job_runs"))


def _patch_to_verdict_cell(repo: dict[str, Any]) -> str:
    ci = repo["agent_loop"].get("ci_verification") or {}
    return format_latency_seconds(ci.get("patch_to_verdict_seconds_median"))


def _slow_improvements_cell(repo: dict[str, Any]) -> str:
    slow = repo["agent_loop"].get("slow_improvement_flags") or {}
    if slow.get("status") != "MEASURED":
        return "NOT_MEASURED"
    return str(slow.get("flagged_count", 0))


def _idle_slot_hours_cell(repo: dict[str, Any]) -> str:
    su = repo["agent_loop"].get("slot_utilisation") or {}
    if su.get("status") != "MEASURED":
        return "NOT_MEASURED"
    return f"{su['idle_slot_hours']}/{su['total_slot_hours']} ({su['idle_share_pct']}%)"


def _orchestrator_tokens_cell(repo: dict[str, Any]) -> str:
    orch = repo["agent_loop"].get("orchestrator_tokens") or {}
    per_pr = orch.get("orchestrator_tokens_per_merged_pr")
    if orch.get("status") != "MEASURED" or not isinstance(per_pr, dict):
        return "NOT_MEASURED"
    return (
        f"in:{per_pr['input_tokens']} cache:{per_pr['cache_read_tokens']} "
        f"out:{per_pr['output_tokens']} ({per_pr['turns']}t)"
    )


def _render_slow_improvement_flags(repos: list[dict[str, Any]]) -> list[str]:
    entries: list[str] = []
    for repo in repos:
        slow = repo["agent_loop"].get("slow_improvement_flags") or {}
        for item in slow.get("flags") or []:
            tag = f"issue:{item['issue']}" if item.get("kind") == "issue" else f"metric:{item.get('metric')}"
            entries.append(f"- `{repo['name']}` `{tag}`: {item.get('reason')}")
    if not entries:
        return []
    return ["", "## Slow Improvement Flags (>2 Attempts Without Large Increments)", "", *entries]


def _render_baseline_comparison(comparison: Mapping[str, Any] | None) -> list[str]:
    if comparison is None:
        return []
    lines = [
        "",
        "## Baseline Latch Comparison",
        "",
        f"- **Improved**: {len(comparison['improvements'])} | **Unchanged**: {comparison['unchanged_count']} | "
        f"**Regressed**: {len(comparison['regressions'])} | "
        f"**Skipped (`NOT_MEASURED`)**: {comparison['skipped_not_measured']}",
    ]
    for item in comparison["regressions"]:
        lines.append(
            f"- Regression `{item['repo']}` `{item['metric']}`: "
            f"{item['baseline']} -> {item['current']} (delta {item['delta']})"
        )
    return lines


def _render_repo_aspects(repo: Mapping[str, Any]) -> list[str]:
    lines = [
        "",
        f"## 12-Aspect Signals: `{repo['name']}`",
        "",
        "| Aspect | Measured Signals | Target |",
        "| --- | --- | --- |",
    ]
    for row in repo["aspects"]:
        lines.append(f"| {row['aspect']} | {row['signals']} | {row['target']} |")
    lines.extend(["", "### Explicit `NOT_MEASURED` Gaps", ""])
    gaps = dict(repo["agent_loop"]["not_measured"])
    ratchet = repo["codebase"].get("target_shallow_wrapper_ratchet", {})
    if ratchet.get("status") == "NOT_MEASURED":
        gaps["target_shallow_wrapper_ratchet"] = f"NOT_MEASURED: {ratchet['reason']}"
    for key, reason in sorted(gaps.items()):
        lines.append(f"- `{key}`: {reason}")
    return lines


def render_markdown(
    report: dict[str, Any],
    *,
    prev_report: Path | None = None,
    prev_scores: Mapping[str, Mapping[int, float]] | None = None,
    prev_means: Mapping[str, float] | None = None,
    include_scorecard: bool = True,
) -> str:
    repos = report.get("repos", [])
    lines: list[str] = [
        f"# Ecosystem Audit Report ({report['generated_at']})",
        "",
        f"- **Target**: `{report['target_score']}+ / 10` per aspect (**advisory only**; latch first, no hard fail yet)",
        f"- **Repositories audited**: {len(repos)}",
        "",
    ]
    if not repos:
        lines.append("No target repositories discovered or supplied.")
        return "\n".join(lines)

    if include_scorecard:
        scorecard_lines, _ = render_scorecard_section(report, prev_report, prev_scores or {}, prev_means or {})
        if scorecard_lines:
            lines.extend([*scorecard_lines, ""])

    header = "| Metric | " + " | ".join(r["name"] for r in repos) + " |"
    sep = "| --- | " + " | ".join("---:" for _ in repos) + " |"
    lines.extend(["## Snapshot Metrics", "", header, sep])

    metric_rows: list[tuple[str, Any]] = [
        ("Commit", lambda r: f"`{r['commit_sha'][:9]}` (`{r['ref']}`)"),
        ("Source files / LOC", lambda r: f"{r['codebase']['src']['files']} / {r['codebase']['src']['loc']:,}"),
        ("Return-typed %", lambda r: format_num(r["codebase"]["src"]["return_typed_pct"], "%")),
        (
            "Files >200L / >350L / >400L",
            lambda r: (
                f"{r['codebase']['src']['files_over_200']} / "
                f"{r['codebase']['src']['files_over_350']} / "
                f"{r['codebase']['src']['files_over_400']}"
            ),
        ),
        ("Max CC / Max nesting", lambda r: f"{r['codebase']['src']['max_cc']} / {r['codebase']['src']['max_nesting']}"),
        ("Import cycles", lambda r: str(r["codebase"]["architecture"]["import_cycle_count"])),
        (
            "Shallow wrappers (audit AST)",
            lambda r: f"{r['codebase']['src']['shallow_wrappers']} ({r['codebase']['src']['shallow_wrapper_pct']}%)",
        ),
        ("Shallow wrappers (target ratchet script: count/functions)", target_ratchet_cell),
        (
            "Bare / broad / silent except",
            lambda r: (
                f"{r['codebase']['src']['bare_except']} / "
                f"{r['codebase']['src']['broad_except']} / "
                f"{r['codebase']['src']['silent_except_pass']}"
            ),
        ),
        ("Unlogged broad except", lambda r: str(r["codebase"]["src"].get("unlogged_broad_except", 0))),
        (
            "Docstrings / `# why:` / prose",
            lambda r: (
                f"{r['codebase']['src']['docstrings_total']} / "
                f"{r['codebase']['src']['why_comments']} / "
                f"{r['codebase']['src']['other_prose_comments']}"
            ),
        ),
        (
            "Tests (`test_*` / LOC / unittest)",
            lambda r: (
                f"{r['codebase']['tests']['test_functions']:,} / "
                f"{r['codebase']['tests']['loc']:,} / "
                f"{r['codebase']['tests']['unittest_imports']}"
            ),
        ),
        (
            "Budgets (over / orphaned / stale)",
            lambda r: (
                f"{r['codebase']['budgets']['over_budget_count']} / "
                f"{r['codebase']['budgets']['orphaned_override_count']} / "
                f"{r['codebase']['budgets']['stale_override_count']}"
                if r["codebase"]["budgets"].get("present")
                else "NOT_MEASURED"
            ),
        ),
        (
            "Pending fragments (files / rows)",
            lambda r: (
                f"{r['agent_loop']['knowledge']['pending_fragment_files']} / "
                f"{r['agent_loop']['knowledge']['pending_fragment_rows']}"
                if r["agent_loop"]["knowledge"].get("present")
                else "NOT_MEASURED"
            ),
        ),
        ("Held-out pass@1", _held_out_cell),
        ("CI flake rate", _flake_rate_cell),
        ("Patch-to-verdict latency (median)", _patch_to_verdict_cell),
        ("Slow improvements (>2 attempts, small increments)", _slow_improvements_cell),
        ("Idle slot-hours (window)", _idle_slot_hours_cell),
        ("Orchestrator tokens / merged PR", _orchestrator_tokens_cell),
        ("Tool-call failure rate (measured/total executions)", tool_call_failure_cell),
        (
            "Reverts in window",
            lambda r: (
                f"{r['agent_loop']['git_history']['revert_commits']}/{r['agent_loop']['git_history']['commits_analyzed']}"
            ),
        ),
    ]
    for label, fn in metric_rows:
        lines.append(f"| {label} | " + " | ".join(fn(r) for r in repos) + " |")

    lines.extend(_render_baseline_comparison(report.get("baseline_comparison")))
    lines.extend(render_history(report.get("held_out_history", [])))
    lines.extend(render_verification_history(report.get("verification_history", [])))
    lines.extend(_render_slow_improvement_flags(repos))

    for repo in repos:
        lines.extend(_render_repo_aspects(repo))

    return "\n".join(lines) + "\n"


def timestamped_report_filename(generated_at: str, *, as_json: bool = False) -> str:
    stamp = generated_at.replace(":", "-")
    ext = "json" if as_json else "md"
    return f"ecosystem-audit-report-{stamp}.{ext}"
