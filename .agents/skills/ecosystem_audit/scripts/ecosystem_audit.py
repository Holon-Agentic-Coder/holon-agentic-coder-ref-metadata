from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ecosystem_audit_aspects import TARGET_SCORE, build_aspect_summary
from ecosystem_audit_report import compare_snapshots, render_markdown, timestamped_report_filename
from ecosystem_audit_scorecard import latest_previous_report, parse_previous_scores
from ecosystem_audit_thresholds import ASPECT_8_LEGACY_FIELD, legacy_error_handling_score
from flow_log_signals import window_start
from held_out_benchmark import (
    OPEN_TASK_FLOORS_RELATIVE_PATH,
    BenchmarkEntrypoint,
    load_open_task_floors,
    saturation_note,
    saturation_verdict,
)
from held_out_history import collect_history
from measure_agent_loop import measure_agent_loop
from measure_codebase import measure_codebase
from orchestrator_tokens import measure_orchestrator_tokens
from slow_improvements import build_slow_improvement_flags, flag_slow_metrics, load_snapshots
from verification_history import collect_verification_history
from worktree import RepoTarget, build_repo_target, discover_repos, temporary_worktree


def audit_target(
    target: RepoTarget,
    window: int = 50,
    harness_root: Path | None = None,
    benchmark_entrypoint: BenchmarkEntrypoint | None = None,
    open_task_floor: dict[str, Any] | None = None,
    window_since: datetime | None = None,
    slot_cap: int | None = None,
    brain_dir: Path | None = None,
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
            window_since=window_since,
            slot_cap=slot_cap,
            brain_dir=brain_dir,
        )
    agent_loop["held_out_benchmark"].update(saturation_verdict(agent_loop["held_out_benchmark"], open_task_floor))
    repo_result: dict[str, Any] = {
        "name": target.name,
        "input_path": str(target.input_path),
        "ref": target.ref,
        "commit_sha": target.commit_sha,
        "codebase": codebase,
        "agent_loop": agent_loop,
        ASPECT_8_LEGACY_FIELD: legacy_error_handling_score(codebase["src"]),
    }
    repo_result["aspects"] = build_aspect_summary(repo_result)
    return repo_result


def parse_benchmark_entrypoints(specs: list[str]) -> dict[str, BenchmarkEntrypoint]:
    entrypoints: dict[str, BenchmarkEntrypoint] = {}
    for spec in specs:
        name, separator, entrypoint = spec.partition("=")
        if not separator or not name:
            raise ValueError(f"--benchmark-entrypoint {spec!r} is not NAME=PROJECT:MODULE")
        entrypoints[name] = BenchmarkEntrypoint.parse(entrypoint)
    return entrypoints


def _default_harness_root() -> Path | None:
    parents = Path(__file__).resolve().parents
    if len(parents) > 4:
        candidate = parents[4]
        if (candidate / ".agents" / "ledger" / "coordinator-failures.jsonl").is_file():
            return candidate
    return None


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Dynamic 12-aspect Holon ecosystem audit")
    parser.add_argument("--repo", action="append", default=None)
    parser.add_argument("--root", type=Path, default=None)
    parser.add_argument("--ref", default=None)
    parser.add_argument("--window", type=int, default=50)
    parser.add_argument("--harness-root", type=Path, default=None)
    parser.add_argument("--json", action="store_true", dest="as_json")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--snapshot-dir", type=Path, default=None)
    parser.add_argument("--write-baseline", type=Path, default=None)
    parser.add_argument("--baseline", type=Path, default=None)
    parser.add_argument("--fail-on-regression", action="store_true")
    parser.add_argument("--benchmark-entrypoint", action="append", default=[])
    parser.add_argument("--history-dir", type=Path, action="append", default=None)
    parser.add_argument("--open-task-floors", type=Path, default=None)
    parser.add_argument("--slot-cap", "--cap", dest="slot_cap", type=int, default=None)
    parser.add_argument("--brain-dir", type=Path, default=None)
    return parser


def _validate_output_flags(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.out is not None and args.out_dir is not None:
        parser.error("--out and --out-dir are mutually exclusive")
    if args.snapshot_dir is not None and args.out_dir is None:
        parser.error("--snapshot-dir requires --out-dir")


def _parsed_benchmark_entrypoints(
    parser: argparse.ArgumentParser, args: argparse.Namespace
) -> dict[str, BenchmarkEntrypoint]:
    try:
        return parse_benchmark_entrypoints(args.benchmark_entrypoint)
    except ValueError as error:
        parser.error(str(error))


def _parsed_open_task_floors(
    parser: argparse.ArgumentParser, args: argparse.Namespace, harness_root: Path | None
) -> dict[str, dict[str, Any]]:
    recorded_floors = harness_root / OPEN_TASK_FLOORS_RELATIVE_PATH if harness_root else None
    try:
        return load_open_task_floors(args.open_task_floors or recorded_floors)
    except ValueError as error:
        parser.error(str(error))


def _attach_comparisons(report: dict[str, Any], args: argparse.Namespace) -> None:
    snapshot_dir = args.snapshot_dir or args.out_dir
    history_dirs = args.history_dir or [d for d in (snapshot_dir, args.out_dir) if d is not None]
    if history_dirs:
        report["held_out_history"] = collect_history(history_dirs, report)
        report["verification_history"] = collect_verification_history(history_dirs, report)
        snapshots = load_snapshots(history_dirs, report)
        for repo in report.get("repos", []):
            metric_flags = flag_slow_metrics(snapshots, repo["name"])
            existing = repo["agent_loop"].get("slow_improvement_flags") or {}
            issue_flags = existing.get("flagged_issues") or []
            repo["agent_loop"]["slow_improvement_flags"] = build_slow_improvement_flags(
                issue_flags, metric_flags, measured=True
            )
            repo["aspects"] = build_aspect_summary(repo)

    if args.baseline is not None:
        baseline_data = json.loads(args.baseline.read_text(encoding="utf-8"))
        report["baseline_comparison"] = compare_snapshots(baseline_data, report)


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _write_timestamped_outputs(
    args: argparse.Namespace, report: dict[str, Any], snapshot_text: str, output_text: str
) -> None:
    snapshot_dir = args.snapshot_dir or args.out_dir
    timestamped_outputs = [
        (snapshot_dir / timestamped_report_filename(report["generated_at"], as_json=True), snapshot_text)
    ]
    if not args.as_json:
        markdown_path = args.out_dir / timestamped_report_filename(report["generated_at"])
        timestamped_outputs.insert(0, (markdown_path, output_text))
    for out_path, text in timestamped_outputs:
        _write_text(out_path, text)
        sys.stdout.write(f"{out_path}\n")


def _render_report_markdown(args: argparse.Namespace, report: dict[str, Any]) -> str:
    prev_report = (
        latest_previous_report(args.out_dir, str(report["generated_at"])) if args.out_dir is not None else None
    )
    prev_scores, prev_means = (
        parse_previous_scores(prev_report.read_text(encoding="utf-8")) if prev_report is not None else ({}, {})
    )
    return render_markdown(report, prev_report=prev_report, prev_scores=prev_scores, prev_means=prev_means)


def _emit_report(args: argparse.Namespace, report: dict[str, Any]) -> None:
    if args.write_baseline is not None:
        _write_text(args.write_baseline, json.dumps(report, indent=2) + "\n")

    snapshot_text = json.dumps(report, indent=2) + "\n"
    output_text = snapshot_text if args.as_json else _render_report_markdown(args, report)
    if args.out_dir is not None:
        _write_timestamped_outputs(args, report, snapshot_text, output_text)
    elif args.out is not None:
        _write_text(args.out, output_text)
    else:
        sys.stdout.write(output_text)


def _warn_saturated_benchmarks(repo_results: list[dict[str, Any]]) -> None:
    for repo in repo_results:
        note = saturation_note(repo["agent_loop"]["held_out_benchmark"])
        if note:
            sys.stderr.write(f"{repo['name']} held-out benchmark {note}\n")


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    _validate_output_flags(parser, args)
    benchmark_entrypoints = _parsed_benchmark_entrypoints(parser, args)

    root = (args.root or Path.cwd()).resolve()
    repo_paths = [Path(p) for p in args.repo] if args.repo else discover_repos(root)
    harness_root = args.harness_root.resolve() if args.harness_root else _default_harness_root()
    open_task_floors = _parsed_open_task_floors(parser, args, harness_root)

    targets = [build_repo_target(path, requested_ref=args.ref) for path in repo_paths]
    now = datetime.now(UTC)
    window_since, window_source = window_start(args.snapshot_dir or args.out_dir, now)
    repo_results = [
        audit_target(
            t,
            window=args.window,
            harness_root=harness_root,
            benchmark_entrypoint=benchmark_entrypoints.get(t.name),
            open_task_floor=open_task_floors.get(t.name),
            window_since=window_since,
            slot_cap=args.slot_cap,
            brain_dir=args.brain_dir,
        )
        for t in targets
    ]
    merged_counts = [
        pr_tl["window_prs"]
        for repo in repo_results
        if isinstance(
            (pr_tl := (repo["agent_loop"].get("slice_economics") or {}).get("pr_timeline") or {}).get("window_prs"),
            int,
        )
    ]
    total_merged_prs = sum(merged_counts) if merged_counts else None
    orchestrator_tokens = measure_orchestrator_tokens(
        brain_dir=args.brain_dir,
        window_since=window_since,
        merged_prs=total_merged_prs,
    )

    report: dict[str, Any] = {
        "schema_version": 1,
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "audit_window": {"since": window_since.strftime("%Y-%m-%dT%H:%M:%SZ"), "source": window_source},
        "target_score": TARGET_SCORE,
        "target_enforced": False,
        "orchestrator_tokens": orchestrator_tokens,
        "repos": repo_results,
    }

    _attach_comparisons(report, args)
    _emit_report(args, report)
    _warn_saturated_benchmarks(repo_results)

    if args.fail_on_regression and report.get("baseline_comparison", {}).get("regressions"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
