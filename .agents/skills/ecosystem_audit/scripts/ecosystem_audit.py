from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from held_out_benchmark import BenchmarkEntrypoint  # noqa: E402
from held_out_history import collect_history, render_history  # noqa: E402
from measure_agent_loop import measure_agent_loop  # noqa: E402
from measure_codebase import measure_codebase  # noqa: E402
from worktree import RepoTarget, build_repo_target, discover_repos, temporary_worktree  # noqa: E402

TARGET_SCORE = 9.5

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
)

ASPECT_TITLES: tuple[str, ...] = (
    "1. Clean Architecture & Layer Boundaries",
    "2. Modularity, Cohesion & File Sizing",
    "3. Complexity & Control Flow",
    "4. Clean Code & Idiomatic Python",
    "5. Intention-Revealing & Self-Doc Code",
    "6. Extensibility & Plug-in Seams",
    "7. Testability, Verification & Determinism",
    "8. Error Handling, Resilience & Failure Modes",
    "9. Security, Isolation, Blast Radius & Guardrail Integrity",
    "10. Observability, Provenance & Knowledge Retention",
    "11. Self-Improvement Efficacy & Non-Regression",
    "12. Agent Loop Efficiency & Inference Economics",
)


def _get_nested(payload: dict[str, Any], dotted_path: str) -> Any:
    current: Any = payload
    for part in dotted_path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _format_num(value: Any, suffix: str = "") -> str:
    if value is None:
        return "NOT_MEASURED"
    return f"{value}{suffix}"


def build_aspect_summary(repo_result: dict[str, Any]) -> list[dict[str, str]]:
    cb = repo_result["codebase"]
    src = cb["src"]
    tests = cb["tests"]
    arch = cb["architecture"]
    budgets = cb["budgets"]
    tooling = cb["tooling"]
    al = repo_result["agent_loop"]
    kn = al["knowledge"]
    gh = al["git_history"]

    typecheckers = ", ".join(tooling["static_typecheckers_configured"]) or "none"
    budget_note = (
        f"over={budgets['over_budget_count']}, orphaned={budgets['orphaned_override_count']}, "
        f"stale={budgets['stale_override_count']}"
        if budgets.get("present")
        else f"budgets={budgets.get('status', 'NOT_MEASURED')}"
    )
    ledger_note = (
        f"extra_stores={len(kn['extra_ledger_stores'])}, chrono_bad={kn['chronological_violations']}, "
        f"pending={kn['pending_fragment_files']}f/{kn['pending_fragment_rows']}r, "
        f"kb={kn['kb_files']}, wisdom={kn['wisdom_files']}"
        if kn.get("present")
        else f"knowledge={kn.get('status', 'NOT_MEASURED')}"
    )
    cal_note = (
        f"cals={kn['calibration_rows']}, ev_err_med={_format_num(kn['ev_error_median'])}, "
        f"bug_drag={kn['bug_ev_drag_count']}"
        if kn.get("present")
        else "cals=NOT_MEASURED"
    )
    eff_note = (
        f"dur_med={_format_num(kn.get('duration_seconds_median'), 's')}, "
        f"tokens_med={_format_num(kn.get('tokens_median'))}, diff_med={_format_num(kn.get('diff_lines_median'))}"
        if kn.get("present")
        else "tokens=NOT_MEASURED, dur=NOT_MEASURED"
    )
    touch_note = _format_num(kn.get("touch_set_precision_mean"))
    held_out = al.get("held_out_benchmark", {})
    pass_note = (
        f"pass@1={_format_num(held_out['pass_at_1'])} ({held_out['passed']}/{held_out['total']})"
        if held_out.get("status") == "MEASURED"
        else "pass@1=NOT_MEASURED"
    )

    summaries = [
        (
            f"cycles={arch['import_cycle_count']}, hubs={len(arch['hub_modules'])}, "
            f"unimported={arch['unimported_module_count']}"
        ),
        (
            f"src_files={src['files']} ({src['loc']}L), >200={src['files_over_200']}, "
            f">350={src['files_over_350']}, {budget_note}, wrappers={src['shallow_wrappers']}"
        ),
        f"max_cc={src['max_cc']}, max_nesting={src['max_nesting']}, noqa={src['noqa_comments']}",
        (
            f"return_typed={_format_num(src['return_typed_pct'], '%')}, typecheckers=[{typecheckers}], "
            f"env_reads={src['direct_env_reads']}, sys_exit={src['sys_exit_calls']}"
        ),
        (
            f"src_docstrings={src['docstrings_total']}, why={src['why_comments']}, "
            f"other_prose={src['other_prose_comments']}"
        ),
        "qualitative review required (Protocols/registries/unified seams)",
        (
            f"test_files={tests['files']} ({tests['loc']}L, {tests['test_functions']} tests), "
            f"unittest={tests['unittest_imports']}, >900L={tests['files_over_900']}; flakiness=NOT_MEASURED"
        ),
        (
            f"bare_except={src['bare_except']}, broad_except={src['broad_except']}, "
            f"silent_pass={src['silent_except_pass']}"
        ),
        (
            f"unpinned_actions={tooling['unpinned_github_actions_count']}, "
            f"unpinned_docker={tooling['unpinned_docker_from_count']}, "
            f"guardrail_commits={gh['guardrail_touch_count']}, "
            f"skip_review_mentions={gh['skip_review_commit_mentions']}, touch_precision={touch_note}"
        ),
        ledger_note,
        (
            f"reverts={gh['revert_commits']}/{gh['commits_analyzed']} ({gh['revert_rate_pct']}%), "
            f"hot_files={len(gh['hot_files'])}, {cal_note}, {pass_note}"
        ),
        f"{eff_note}; tool_fail_rate=NOT_MEASURED; compaction_loss=NOT_MEASURED",
    ]
    return [
        {"aspect": title, "signals": signal, "target": f"{TARGET_SCORE}+ (advisory, not enforced)"}
        for title, signal in zip(ASPECT_TITLES, summaries, strict=True)
    ]


def audit_target(
    target: RepoTarget,
    window: int = 50,
    harness_root: Path | None = None,
    benchmark_entrypoint: BenchmarkEntrypoint | None = None,
) -> dict[str, Any]:
    with temporary_worktree(target.git_dir, target.commit_sha) as wt:
        codebase = measure_codebase(wt)
        agent_loop = measure_agent_loop(
            wt,
            target.git_dir,
            target.commit_sha,
            window=window,
            harness_root=harness_root,
            benchmark_entrypoint=benchmark_entrypoint,
        )
    repo_result: dict[str, Any] = {
        "name": target.name,
        "input_path": str(target.input_path),
        "ref": target.ref,
        "commit_sha": target.commit_sha,
        "codebase": codebase,
        "agent_loop": agent_loop,
    }
    repo_result["aspects"] = build_aspect_summary(repo_result)
    return repo_result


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
    held_out = repo["agent_loop"].get("held_out_benchmark", {})
    if held_out.get("status") != "MEASURED":
        return "NOT_MEASURED"
    return f"{held_out['pass_at_1']} ({held_out['passed']}/{held_out['total']})"


def parse_benchmark_entrypoints(specs: list[str]) -> dict[str, BenchmarkEntrypoint]:
    entrypoints: dict[str, BenchmarkEntrypoint] = {}
    for spec in specs:
        name, separator, entrypoint = spec.partition("=")
        if not separator or not name:
            raise ValueError(f"--benchmark-entrypoint {spec!r} is not NAME=PROJECT:MODULE")
        entrypoints[name] = BenchmarkEntrypoint.parse(entrypoint)
    return entrypoints


def render_markdown(report: dict[str, Any]) -> str:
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

    header = "| Metric | " + " | ".join(r["name"] for r in repos) + " |"
    sep = "| --- | " + " | ".join("---:" for _ in repos) + " |"
    lines.extend(["## Snapshot Metrics", "", header, sep])

    metric_rows: list[tuple[str, Any]] = [
        ("Commit", lambda r: f"`{r['commit_sha'][:9]}` (`{r['ref']}`)"),
        ("Source files / LOC", lambda r: f"{r['codebase']['src']['files']} / {r['codebase']['src']['loc']:,}"),
        ("Return-typed %", lambda r: _format_num(r["codebase"]["src"]["return_typed_pct"], "%")),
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
            "Shallow wrappers",
            lambda r: f"{r['codebase']['src']['shallow_wrappers']} ({r['codebase']['src']['shallow_wrapper_pct']}%)",
        ),
        (
            "Bare / broad / silent except",
            lambda r: (
                f"{r['codebase']['src']['bare_except']} / "
                f"{r['codebase']['src']['broad_except']} / "
                f"{r['codebase']['src']['silent_except_pass']}"
            ),
        ),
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
        (
            "Reverts in window",
            lambda r: (
                f"{r['agent_loop']['git_history']['revert_commits']}/{r['agent_loop']['git_history']['commits_analyzed']}"
            ),
        ),
    ]
    for label, fn in metric_rows:
        lines.append(f"| {label} | " + " | ".join(fn(r) for r in repos) + " |")

    comparison = report.get("baseline_comparison")
    if comparison is not None:
        imp_count = len(comparison["improvements"])
        reg_count = len(comparison["regressions"])
        unch_count = comparison["unchanged_count"]
        skip_count = comparison["skipped_not_measured"]
        lines.extend(
            [
                "",
                "## Baseline Latch Comparison",
                "",
                f"- **Improved**: {imp_count} | **Unchanged**: {unch_count} | "
                f"**Regressed**: {reg_count} | **Skipped (`NOT_MEASURED`)**: {skip_count}",
            ]
        )
        for item in comparison["regressions"]:
            lines.append(
                f"- Regression `{item['repo']}` `{item['metric']}`: "
                f"{item['baseline']} -> {item['current']} (delta {item['delta']})"
            )

    lines.extend(render_history(report.get("held_out_history", [])))

    for repo in repos:
        lines.extend(
            [
                "",
                f"## 12-Aspect Signals: `{repo['name']}`",
                "",
                "| Aspect | Measured Signals | Target |",
                "| --- | --- | --- |",
            ]
        )
        for row in repo["aspects"]:
            lines.append(f"| {row['aspect']} | {row['signals']} | {row['target']} |")
        lines.extend(["", "### Explicit `NOT_MEASURED` Gaps", ""])
        for key, reason in sorted(repo["agent_loop"]["not_measured"].items()):
            lines.append(f"- `{key}`: {reason}")

    return "\n".join(lines) + "\n"


def timestamped_report_filename(generated_at: str, *, as_json: bool = False) -> str:
    stamp = generated_at.replace(":", "-")
    ext = "json" if as_json else "md"
    return f"ecosystem-audit-report-{stamp}.{ext}"


def _default_harness_root() -> Path | None:
    parents = Path(__file__).resolve().parents
    if len(parents) > 4:
        candidate = parents[4]
        if (candidate / ".agents" / "ledger" / "coordinator-failures.jsonl").is_file():
            return candidate
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Dynamic 12-aspect Holon ecosystem audit")
    parser.add_argument("--repo", action="append", default=None)
    parser.add_argument("--root", type=Path, default=None)
    parser.add_argument("--ref", default=None)
    parser.add_argument("--window", type=int, default=50)
    parser.add_argument("--harness-root", type=Path, default=None)
    parser.add_argument("--json", action="store_true", dest="as_json")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--write-baseline", type=Path, default=None)
    parser.add_argument("--baseline", type=Path, default=None)
    parser.add_argument("--fail-on-regression", action="store_true")
    parser.add_argument("--benchmark-entrypoint", action="append", default=[])
    parser.add_argument("--history-dir", type=Path, default=None)
    args = parser.parse_args(argv)

    if args.out is not None and args.out_dir is not None:
        parser.error("--out and --out-dir are mutually exclusive")
    try:
        benchmark_entrypoints = parse_benchmark_entrypoints(args.benchmark_entrypoint)
    except ValueError as error:
        parser.error(str(error))

    root = (args.root or Path.cwd()).resolve()
    repo_paths = [Path(p) for p in args.repo] if args.repo else discover_repos(root)
    harness_root = args.harness_root.resolve() if args.harness_root else _default_harness_root()

    targets = [build_repo_target(path, requested_ref=args.ref) for path in repo_paths]
    repo_results = [
        audit_target(
            t,
            window=args.window,
            harness_root=harness_root,
            benchmark_entrypoint=benchmark_entrypoints.get(t.name),
        )
        for t in targets
    ]

    report: dict[str, Any] = {
        "schema_version": 1,
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "target_score": TARGET_SCORE,
        "target_enforced": False,
        "repos": repo_results,
    }

    history_dir = args.history_dir or args.out_dir
    if history_dir is not None:
        report["held_out_history"] = collect_history(history_dir, report)

    if args.baseline is not None:
        baseline_data = json.loads(args.baseline.read_text(encoding="utf-8"))
        report["baseline_comparison"] = compare_snapshots(baseline_data, report)

    if args.write_baseline is not None:
        args.write_baseline.parent.mkdir(parents=True, exist_ok=True)
        args.write_baseline.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    output_text = json.dumps(report, indent=2) + "\n" if args.as_json else render_markdown(report)
    if args.out_dir is not None:
        out_path = args.out_dir / timestamped_report_filename(report["generated_at"], as_json=args.as_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output_text, encoding="utf-8")
        sys.stdout.write(f"{out_path}\n")
    elif args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output_text, encoding="utf-8")
    else:
        sys.stdout.write(output_text)

    if args.fail_on_regression and report.get("baseline_comparison", {}).get("regressions"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
