from __future__ import annotations

import re
import statistics
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any

from flow_attempts import Attempt, collect_attempts, pid_is_alive
from flow_log_signals import review_iteration_counts, stage4_ci_wait, stage4_gaps
from gh_pr_timeline import PrTimeline, fetch_pr_timelines, timeline_metrics
from measure_agent_loop_ledger import collect_execution_rows, median_or_none, read_jsonl

SIZE_BANDS: tuple[tuple[str, int, int | None], ...] = (("small", 0, 14), ("medium", 15, 30), ("large", 31, None))
MIN_CORRELATION_FLOWS = 3
SLOT_HOURS_SCOPE = (
    "every wrapper attempt per flow slug (todo/flow-<slug>.log LAUNCH/RESUME blocks, .subagent/flow_runs.jsonl rows, "
    "else the latest state file), attempt start to its last log line, summed over attempts; merge-queue wait excluded"
)
EV_NORMALISATION = (
    "credited EV divided by the mean absolute actual EV of this repository's merged flows, so a merged flow of average "
    "magnitude scores 1.0 in either repository; reported per repository and never summed across repositories"
)
HALT_SUMMARY_STATUSES = frozenset({"failed", "halted_for_human", "sync_conflict"})
INTENT_SLUG = re.compile(r"(?:^|/)I-\d+-(?P<slug>[^/]+)")
STATIC_NOT_MEASURED: dict[str, str] = {
    "slice_diff_package_dispersion": "NOT_MEASURED: calibration rows record files_changed, not paths per package",
    "slice_intent_concerns": "NOT_MEASURED: intents record no count of distinct concerns",
}
GH_METRICS = (
    "slice_recut_rate",
    "slice_review_iterations_window_median",
    "consensus_reviews_posted_median",
    "slice_merge_queue_wait_median",
    "slice_merge_queue_wait_median_all",
    "slice_ready_to_queue_median",
    "slice_ready_to_queue_median_all",
)
TIMELINE_KEYS = (*GH_METRICS[2:], "slice_merge_queue_wait_longest", "window_prs", "window_queued_prs")
LOG_REVIEW_ITERATIONS = "slice_review_iterations_median"
TimelineFetch = Callable[[str], list[PrTimeline] | None]


@dataclass(frozen=True)
class FlowRecord:
    slug: str
    merged: bool
    halted: bool
    resumed: bool
    files_changed: int | None
    predicted_ev: float | None
    actual_ev: float | None
    slot_hours: float | None
    attempts: int = 1
    recut: bool = False
    ledger_halted: bool = False

    @property
    def halted_any(self) -> bool:
        return self.halted or self.ledger_halted

    @property
    def calibration_error(self) -> float | None:
        if self.predicted_ev is None or self.actual_ev is None:
            return None
        return round(abs(self.predicted_ev - self.actual_ev), 3)

    @property
    def risk_events(self) -> int:
        return int(self.halted_any) + int(self.resumed) + int(self.recut)


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value)


def origin_repo(git_dir: Path) -> str | None:
    res = subprocess.run(
        ["git", "--no-optional-locks", "--git-dir", str(git_dir), "config", "--get", "remote.origin.url"],
        capture_output=True,
        text=True,
        check=False,
    )
    url = res.stdout.strip().rstrip("/").removesuffix(".git")
    parts = url.replace(":", "/").split("/")
    if res.returncode != 0 or len(parts) < 2 or not parts[-1]:
        return None
    return f"{parts[-2]}/{parts[-1]}"


def execution_rows(worktree: Path) -> list[dict[str, Any]]:
    ledger_dir = worktree / "holon-knowledge" / "ledger"
    store = ledger_dir / "executions.jsonl"
    canonical = read_jsonl(store)[0] if store.is_file() else []
    return collect_execution_rows(ledger_dir, canonical) if ledger_dir.is_dir() else []


def calibrations_by_report(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {
        str(row["calibration_report_path"]): row
        for row in rows
        if row.get("action_origin") == "calibration" and row.get("calibration_report_path")
    }


def raw_execution_rows(worktree: Path) -> list[dict[str, Any]]:
    ledger_dir = worktree / "holon-knowledge" / "ledger"
    stores = [ledger_dir / "executions.jsonl", *sorted((ledger_dir / "pending" / "executions").glob("*.jsonl"))]
    return [row for store in stores if store.is_file() for row in read_jsonl(store)[0]]


def ledger_halted_slugs(rows: list[dict[str, Any]]) -> set[str]:
    return {
        found.group("slug")
        for row in rows
        if row.get("entry_type") == "summary" and row.get("status") in HALT_SUMMARY_STATUSES
        for branch in (row.get("plan_branch"), row.get("execution_branch"))
        if (found := INTENT_SLUG.search(str(branch or "")))
    }


def _ledger_halted(slug: str, halted_slugs: set[str]) -> bool:
    return slug in halted_slugs or (len(slug) >= 32 and any(halted.startswith(slug) for halted in halted_slugs))


def _slot_hours(attempts: list[Attempt]) -> float | None:
    hours = [hours for attempt in attempts if (hours := attempt.slot_hours) is not None]
    return round(sum(hours), 3) if hours else None


def flow_record(slug: str, attempts: list[Attempt], calibration: dict[str, Any] | None) -> FlowRecord:
    cal = calibration or {}
    actual = cal.get("actual_metrics") or {}
    files_changed = _number(actual.get("files_changed"))
    ran = [attempt for attempt in attempts if attempt.reached_stage] or attempts
    return FlowRecord(
        slug=slug,
        merged=calibration is not None,
        halted=any(attempt.halted for attempt in attempts),
        resumed=len(ran) > 1 or any(attempt.resumed for attempt in attempts),
        files_changed=int(files_changed) if files_changed is not None else None,
        predicted_ev=_number((cal.get("predicted_metrics") or {}).get("ev")),
        actual_ev=_number(actual.get("ev")),
        slot_hours=_slot_hours(attempts),
        attempts=len(attempts),
    )


def _belongs(attempts: list[Attempt], repo: str | None) -> bool:
    name = repo.split("/")[-1] if repo else None
    return name is not None and any(
        attempt.repo == name or f"/{repo}/pull/" in (attempt.pr_url or "") for attempt in attempts
    )


def collect_flow_records(
    worktree: Path, git_dir: Path, harness_root: Path, pid_alive: Callable[[int], bool] = pid_is_alive
) -> list[FlowRecord]:
    rows = execution_rows(worktree)
    # why: superseded summaries are dropped by execution_rows, so a halt the engine later recovered from is read raw
    calibrations, halted_slugs = calibrations_by_report(rows), ledger_halted_slugs(raw_execution_rows(worktree))
    repo = origin_repo(git_dir)
    records: list[FlowRecord] = []
    for slug, attempts in collect_attempts(harness_root, pid_alive).items():
        reports = [path for attempt in attempts for path in attempt.calibration_files if path in calibrations]
        calibration = calibrations[reports[-1]] if reports else None
        if calibration is not None or _belongs(attempts, repo):
            record = flow_record(slug, attempts, calibration)
            records.append(replace(record, ledger_halted=_ledger_halted(slug, halted_slugs)))
    return records


def size_band(files_changed: int | None) -> str | None:
    if files_changed is None:
        return None
    for name, low, high in SIZE_BANDS:
        if files_changed >= low and (high is None or files_changed <= high):
            return name
    return None


def _rate(count: int, total: int) -> float | None:
    return round(count / total, 3) if total else None


def _credited_ev(flows: list[FlowRecord]) -> float:
    return sum(flow.actual_ev for flow in flows if flow.merged and not flow.recut and flow.actual_ev is not None)


def risk_adjusted_ev_per_slot_hour(flows: list[FlowRecord]) -> float | None:
    hours = sum(flow.slot_hours for flow in flows if flow.slot_hours)
    return round(_credited_ev(flows) / hours, 3) if hours else None


def normalised_ev_per_slot_hour(flows: list[FlowRecord]) -> float | None:
    merged_ev = [abs(flow.actual_ev) for flow in flows if flow.merged and flow.actual_ev is not None]
    hours = sum(flow.slot_hours for flow in flows if flow.slot_hours)
    scale = statistics.mean(merged_ev) if merged_ev else 0.0
    if not hours or scale <= 0:
        return None
    return round(_credited_ev(flows) / scale / hours, 3)


def _variance(values: list[float]) -> float | None:
    return round(statistics.pvariance(values), 3) if len(values) >= 2 else None


def _halt_rates(flows: list[FlowRecord]) -> dict[str, float | None]:
    return {
        "halt_rate": _rate(sum(flow.halted_any for flow in flows), len(flows)),
        "wrapper_halt_rate": _rate(sum(flow.halted for flow in flows), len(flows)),
        "ledger_halt_rate": _rate(sum(flow.ledger_halted for flow in flows), len(flows)),
    }


def _band_summary(flows: list[FlowRecord]) -> dict[str, Any]:
    errors = [err for flow in flows if (err := flow.calibration_error) is not None]
    return {
        "flows": len(flows),
        "merged": sum(flow.merged for flow in flows),
        "attempts": sum(flow.attempts for flow in flows),
        "slot_hours": round(sum(flow.slot_hours or 0.0 for flow in flows), 3),
        "ev_per_slot_hour": risk_adjusted_ev_per_slot_hour(flows),
        **_halt_rates(flows),
        "calibration_error_median": median_or_none(errors),
    }


def entropy_risk_correlation(flows: list[FlowRecord]) -> float | None:
    pairs = [(err, float(flow.risk_events)) for flow in flows if (err := flow.calibration_error) is not None]
    if len(pairs) < MIN_CORRELATION_FLOWS:
        return None
    try:
        return round(statistics.correlation([p[0] for p in pairs], [p[1] for p in pairs]), 3)
    except statistics.StatisticsError:
        return None


def summarise_flows(flows: list[FlowRecord]) -> dict[str, Any]:
    errors = [err for flow in flows if (err := flow.calibration_error) is not None]
    hours = [flow.slot_hours for flow in flows if flow.slot_hours is not None]
    return {
        "flows": len(flows),
        "merged_flows": sum(flow.merged for flow in flows),
        "attempts": sum(flow.attempts for flow in flows),
        "flows_with_slot_hours": len(hours),
        "slot_hours_scope": SLOT_HOURS_SCOPE,
        "risk_adjusted_ev_per_slot_hour": risk_adjusted_ev_per_slot_hour(flows),
        "normalised_ev_per_slot_hour": normalised_ev_per_slot_hour(flows),
        "ev_normalisation": EV_NORMALISATION,
        "bands": {
            name: _band_summary([flow for flow in flows if size_band(flow.files_changed) == name])
            for name, _, _ in SIZE_BANDS
        },
        "unbanded_flows": sum(size_band(flow.files_changed) is None for flow in flows),
        "entropy": {
            "calibration_error_median": median_or_none(errors),
            "calibration_error_variance": _variance(errors),
            "slot_hours_variance": _variance(hours),
        },
        "risk": {
            **_halt_rates(flows),
            "resume_rate": _rate(sum(flow.resumed for flow in flows), len(flows)),
        },
        "entropy_risk_correlation": entropy_risk_correlation(flows),
    }


def _timeline(
    repo: str | None, flows: list[FlowRecord], fetch: TimelineFetch, since: datetime | None
) -> dict[str, Any] | None:
    timelines = fetch(repo) if repo else None
    if timelines is None:
        return None
    return timeline_metrics(timelines, {flow.slug for flow in flows if flow.merged}, since)


def review_loop(timeline: dict[str, Any] | None, counts: dict[str, int], since: datetime | None) -> dict[str, Any]:
    loop: dict[str, Any] = {key: (timeline or {}).get(key) for key in TIMELINE_KEYS}
    window_slugs = set((timeline or {}).get("window_merged_slugs") or ())
    loop[LOG_REVIEW_ITERATIONS] = median_or_none([float(count) for count in counts.values()])
    loop["slice_review_iterations_window_median"] = (
        median_or_none([float(count) for slug, count in counts.items() if slug in window_slugs]) if timeline else None
    )
    loop["window_since"] = since.strftime("%Y-%m-%dT%H:%M:%SZ") if since else None
    return loop


def _gaps(summary: dict[str, Any], timeline: dict[str, Any] | None, loop: dict[str, Any]) -> dict[str, str]:
    gaps = {**STATIC_NOT_MEASURED, **stage4_gaps(summary["stage4_ci_wait"])}
    for metric in GH_METRICS:
        if timeline is None:
            gaps[metric] = "NOT_MEASURED: the gh PR timeline could not be read (gh missing, offline or refused)"
        elif loop.get(metric, timeline.get(metric)) is None:
            gaps[metric] = "NOT_MEASURED: no merged flow PR of this repository in the audit window carries the event"
    if loop[LOG_REVIEW_ITERATIONS] is None:
        gaps[LOG_REVIEW_ITERATIONS] = (
            "NOT_MEASURED: no merged flow's log records a '[Review Loop] Starting review iteration'"
        )
    if summary["risk_adjusted_ev_per_slot_hour"] is None:
        gaps["risk_adjusted_ev_per_slot_hour"] = "NOT_MEASURED: no flow attempt for this repository carries times"
    if summary["entropy_risk_correlation"] is None:
        gaps["entropy_risk_correlation"] = (
            f"NOT_MEASURED: fewer than {MIN_CORRELATION_FLOWS} calibrated flows or constant entropy or risk"
        )
    return gaps


def measure_slice_economics(
    worktree: Path,
    git_dir: Path,
    harness_root: Path | None,
    fetch_timelines: TimelineFetch = fetch_pr_timelines,
    pid_alive: Callable[[int], bool] = pid_is_alive,
    window_since: datetime | None = None,
) -> dict[str, Any]:
    if harness_root is None or not (harness_root / ".subagent").is_dir():
        reason = "NOT_MEASURED: no harness flow state directory (.subagent) supplied"
        measured_elsewhere = (
            *GH_METRICS,
            LOG_REVIEW_ITERATIONS,
            "stage4_ci_wait_slot_hours",
            "risk_adjusted_ev_per_slot_hour",
        )
        gaps = {**STATIC_NOT_MEASURED, **dict.fromkeys(measured_elsewhere, reason)}
        return {"status": "NOT_MEASURED", "reason": reason, "not_measured": gaps}
    flows = collect_flow_records(worktree, git_dir, harness_root, pid_alive)
    since = window_since
    timeline = _timeline(origin_repo(git_dir), flows, fetch_timelines, since) if any(f.merged for f in flows) else None
    recut = set((timeline or {}).get("recut_slugs") or ())
    flows = [replace(flow, recut=flow.slug in recut) for flow in flows]
    summary = summarise_flows(flows)
    summary["risk"]["recut_rate"] = (timeline or {}).get("slice_recut_rate")
    summary["stage4_ci_wait"] = stage4_ci_wait(harness_root, [flow.slug for flow in flows], since)
    counts = review_iteration_counts(harness_root, [flow.slug for flow in flows if flow.merged])
    loop = review_loop(timeline, counts, since)
    return {"status": "MEASURED", **summary, "pr_timeline": loop, "not_measured": _gaps(summary, timeline, loop)}
