#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import batch_ledger  # noqa: E402
import combined_check  # noqa: E402
from pr_readiness_evaluate import (  # noqa: E402
    CALIBRATION_FILE_RE,
    CLOSED_OR_MERGED_STATES,
    DEFAULT_REPO,
    ENSEMBLE_VERDICT_RE,
    FAIL_CONCLUSIONS,
    PASS_CONCLUSIONS,
    PR_URL_RE,
    CheckRow,
    ReadinessReport,
    evaluate_pr,
    parse_pr_target,
)
from pr_readiness_report import (  # noqa: E402
    _format_sweep_report,
    _origin_main_sha,
    check_batch,
    fetch_open_prs,
    fetch_pr_data,
    format_batch_line,
    format_markdown,
)

__all__ = [
    "CALIBRATION_FILE_RE",
    "CLOSED_OR_MERGED_STATES",
    "DEFAULT_REPO",
    "ENSEMBLE_VERDICT_RE",
    "FAIL_CONCLUSIONS",
    "PASS_CONCLUSIONS",
    "PR_URL_RE",
    "CheckRow",
    "ReadinessReport",
    "evaluate_pr",
    "parse_pr_target",
    "check_batch",
    "fetch_open_prs",
    "fetch_pr_data",
    "format_batch_line",
    "format_markdown",
]


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Check per-head PR readiness (consensus, calibration, CI).")
    parser.add_argument("pr", nargs="*", help="PR numbers or GitHub pull request URLs; two or more form a batch.")
    parser.add_argument(
        "--combined",
        action="store_true",
        help="Also run the target's suites on origin/main with every ready PR merged in (implied for a batch).",
    )
    parser.add_argument(
        "--verify-sweep",
        action="store_true",
        help="Verify the PR list against recorded BATCH READY rows on current origin/main without running suites.",
    )
    parser.add_argument(
        "--allow-partial-sweep",
        action="store_true",
        help="Allow --verify-sweep when other ready open PRs on the target repository are omitted.",
    )
    parser.add_argument(
        "--all-ready",
        action="store_true",
        help="Include all ready open PRs on the target repository.",
    )
    parser.add_argument(
        "--target-dir", type=Path, default=None, help="Git checkout of the target (default apps/<repo>/main)."
    )
    parser.add_argument(
        "--suite", action="append", dest="suites", default=None, help="Suite to run in the combined check (repeatable)."
    )
    parser.add_argument("--repo", default=DEFAULT_REPO, help="GitHub owner/repo when pr is a number.")
    parser.add_argument("--checkpoint", type=Path, default=None, help="Optional flow checkpoint/state JSON path.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit structured JSON output.")
    parser.add_argument(
        "--record",
        action="store_true",
        help="Exit 0 even when not ready (used when recording merge-time state in post-pr-merge).",
    )
    return parser


def _evaluate_targets(
    args: argparse.Namespace,
    fetcher: Callable[[str, int], dict[str, Any]],
    open_prs_fn: Callable[[str], list[dict[str, Any]]],
) -> list[ReadinessReport]:
    checkpoint_data = json.loads(args.checkpoint.read_text(encoding="utf-8")) if args.checkpoint else None
    reports = []
    for target in args.pr:
        repo, pr_number = parse_pr_target(target, args.repo)
        reports.append(evaluate_pr(fetcher(repo, pr_number), repo=repo, checkpoint=checkpoint_data))
    if not args.all_ready:
        return reports
    repos = {report.repo for report in reports}
    target_repo = repos.pop() if len(repos) == 1 else args.repo
    if len(repos) > 1:
        return reports
    seen = {report.pr_number for report in reports}
    for data in sorted(open_prs_fn(target_repo), key=lambda item: int(item.get("number") or 0)):
        if data.get("isDraft"):
            continue
        number = int(data.get("number") or 0)
        if number in seen:
            continue
        report = evaluate_pr(data, repo=target_repo)
        if report.ready:
            reports.append(report)
            seen.add(number)
    return reports


def _omitted_ready_prs(
    target_repo: str,
    included: set[int],
    open_prs_fn: Callable[[str], list[dict[str, Any]]],
) -> list[int]:
    omitted: list[int] = []
    for data in open_prs_fn(target_repo):
        number = int(data.get("number") or 0)
        if number in included or data.get("isDraft"):
            continue
        if evaluate_pr(data, repo=target_repo).ready:
            omitted.append(number)
    return sorted(omitted)


def _sweep_ledger_result(
    reports: list[ReadinessReport],
    target_repo: str,
    base_sha: str,
    ledger: Path | None,
) -> dict[str, Any]:
    heads = {report.pr_number: report.head_sha for report in reports if report.state not in CLOSED_OR_MERGED_STATES}
    if not heads:
        return {"ok": False, "repo": target_repo, "base_sha": base_sha, "ready_prs": [], "held": []}
    return batch_ledger.verify_sweep(ledger or batch_ledger.LEDGER, target_repo, base_sha, heads)


def _verify_sweep(
    args: argparse.Namespace,
    reports: list[ReadinessReport],
    ledger: Path | None,
    base_sha_fn: Callable[[Path], str],
    open_prs_fn: Callable[[str], list[dict[str, Any]]],
) -> int:
    repos = {report.repo for report in reports}
    if len(repos) > 1:
        print(f"SWEEP BLOCKED: a sweep covers one target repository, got {sorted(repos)}")
        return 1
    target_repo = repos.pop() if repos else args.repo
    target_dir = args.target_dir or combined_check.default_target_dir(target_repo)
    result = _sweep_ledger_result(reports, target_repo, base_sha_fn(target_dir), ledger)
    for report in reports:
        if report.state in CLOSED_OR_MERGED_STATES:
            result["held"].append({"number": report.pr_number, "reason": f"PR is {report.state} (post-merge due)"})
            result["ok"] = False
    omitted = _omitted_ready_prs(target_repo, {report.pr_number for report in reports}, open_prs_fn)
    if omitted:
        result["omitted_ready_prs"] = omitted
        result["allow_partial_sweep"] = bool(args.allow_partial_sweep)
        if not args.allow_partial_sweep:
            result["ok"] = False
    print(json.dumps(result, indent=2) if args.as_json else _format_sweep_report(result))
    return 0 if result["ok"] else 1


def _single_pr_exit_code(report: ReadinessReport, record: bool) -> int:
    if report.ready or record:
        return 0
    if report.state == "MERGED":
        return 2
    if report.state == "CLOSED":
        return 3
    return 1


def main(
    argv: list[str] | None = None,
    fetcher: Callable[[str, int], dict[str, Any]] = fetch_pr_data,
    combine: Callable[..., combined_check.CombinedResult] = combined_check.run,
    ledger: Path | None = None,
    ci_state: Callable[[str, str], str | None] = combined_check.main_ci_state,
    base_sha_fn: Callable[[Path], str] = _origin_main_sha,
    list_open_prs: Callable[[str], list[dict[str, Any]]] | None = None,
) -> int:
    parser = _argument_parser()
    args = parser.parse_args(argv)
    if not args.pr and not args.all_ready:
        parser.error("the following arguments are required: pr (unless --all-ready is set)")
    open_prs_fn = list_open_prs or (fetch_open_prs if fetcher is fetch_pr_data else lambda _repo: [])
    reports = _evaluate_targets(args, fetcher, open_prs_fn)

    if args.verify_sweep:
        return _verify_sweep(args, reports, ledger, base_sha_fn, open_prs_fn)

    if not reports:
        print(f"no ready open PRs on {args.repo}")
        return 0

    for report in reports:
        print(json.dumps(asdict(report), indent=2) if args.as_json else format_markdown(report))

    if len(reports) == 1 and not args.combined:
        return _single_pr_exit_code(reports[0], args.record)

    return _run_batch(args, reports, combine, ledger, ci_state)


def _run_batch(
    args: argparse.Namespace,
    reports: list[ReadinessReport],
    combine: Callable[..., combined_check.CombinedResult],
    ledger: Path | None,
    ci_state: Callable[[str, str], str | None],
) -> int:
    target_dir = args.target_dir or combined_check.default_target_dir(reports[0].repo)
    try:
        batch_ready, line, result = check_batch(
            reports, target_dir, args.suites or list(combined_check.DEFAULT_SUITES), combine, ci_state
        )
    except combined_check.CombinedCheckError as error:
        batch_ready, line, result = False, f"batch not ready: combined check could not run: {error}", None
    ledger = ledger or batch_ledger.LEDGER
    heads = [(report.pr_number, report.head_sha) for report in reports]
    row = batch_ledger.batch_row(
        reports[0].repo, heads, result.base_sha if result else None, batch_ready, line, result.flaky if result else ()
    )
    batch_ledger.append(row, ledger)
    print()
    print(f"Batch verdict recorded in {ledger}")
    print(line)
    return 0 if (batch_ready or args.record) else 1


if __name__ == "__main__":
    sys.exit(main())
