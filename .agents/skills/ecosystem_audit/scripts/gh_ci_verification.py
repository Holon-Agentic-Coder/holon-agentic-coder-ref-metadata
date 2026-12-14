from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import datetime
from typing import Any

from gh_ci_fetch import (
    fetch_graphql_ci,
    fetch_required_contexts,
    fetch_rerun_attempt_jobs,
    relevant_workflow_runs,
    run_gh_json,
)
from gh_pr_timeline import GhRunner, run_gh

DEFAULT_RUN_LIMIT = 50
DEFAULT_GRAPHQL_LIMIT = 30
FAILURE_CONCLUSIONS = frozenset({"failure", "timed_out"})
MEASURED_CONCLUSIONS = frozenset({"success", "failure", "timed_out"})

_CACHE: dict[tuple[str, int], dict[str, Any]] = {}


def _parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _not_measured(reason: str) -> dict[str, Any]:
    return {
        "status": "NOT_MEASURED",
        "reason": f"NOT_MEASURED: {reason}",
        "flake_rate": "NOT_MEASURED",
        "flake_rate_by_job": {},
        "patch_to_verdict_seconds_median": "NOT_MEASURED",
    }


def _add_job_sample(
    samples: dict[tuple[str, str], dict[tuple[str, str, str], datetime]],
    head_sha: str,
    job_name: str,
    conclusion: str,
    started_at: Any,
    completed_at: Any,
) -> None:
    if not head_sha or not job_name or conclusion not in MEASURED_CONCLUSIONS:
        return
    stamp = _parse_ts(completed_at) or _parse_ts(started_at)
    if stamp is None:
        return
    key = (str(started_at or ""), str(completed_at or ""), conclusion)
    samples[(head_sha, job_name)][key] = stamp


def _collect_commit_samples(
    commit: dict[str, Any],
    samples: dict[tuple[str, str], dict[tuple[str, str, str], datetime]],
) -> None:
    sha = str(commit.get("oid") or "")
    suites = ((commit.get("checkSuites") or {}).get("nodes")) or []
    for suite in suites:
        if not isinstance(suite, dict):
            continue
        for check in ((suite.get("checkRuns") or {}).get("nodes")) or []:
            if isinstance(check, dict):
                _add_job_sample(
                    samples,
                    sha,
                    str(check.get("name") or ""),
                    str(check.get("conclusion") or "").lower(),
                    check.get("startedAt"),
                    check.get("completedAt"),
                )


def _is_flaky_sequence(events: list[tuple[datetime, str]]) -> bool:
    seen_failure = False
    for _, conclusion in sorted(events, key=lambda item: item[0]):
        if conclusion in FAILURE_CONCLUSIONS:
            seen_failure = True
        elif conclusion == "success" and seen_failure:
            return True
    return False


def _compute_flake_rates(
    samples: dict[tuple[str, str], dict[tuple[str, str, str], datetime]],
) -> tuple[float | None, int, int, dict[str, dict[str, Any]]]:
    job_totals: dict[str, int] = defaultdict(int)
    job_flaky: dict[str, int] = defaultdict(int)
    for (_, job_name), observations in samples.items():
        job_totals[job_name] += 1
        events = [(stamp, key[2]) for key, stamp in observations.items()]
        if _is_flaky_sequence(events):
            job_flaky[job_name] += 1
    total_runs = sum(job_totals.values())
    flaky_runs = sum(job_flaky.values())
    overall = round(flaky_runs / total_runs, 4) if total_runs else None
    per_job = {
        name: {
            "flake_rate": round(job_flaky[name] / total, 4),
            "flaky_runs": job_flaky[name],
            "total_runs": total,
        }
        for name, total in sorted(job_totals.items(), key=lambda item: (-job_flaky[item[0]] / item[1], item[0]))
    }
    return overall, flaky_runs, total_runs, per_job


def _force_push_timestamp(pr: dict[str, Any], sha: str) -> datetime | None:
    events = ((pr.get("timelineItems") or {}).get("nodes")) or []
    stamps: list[datetime] = []
    for event in events:
        if not isinstance(event, dict):
            continue
        after_oid = (event.get("afterCommit") or {}).get("oid")
        stamp = _parse_ts(event.get("createdAt"))
        if after_oid == sha and stamp is not None:
            stamps.append(stamp)
    return max(stamps) if stamps else None


def _suite_push_timestamp(commit: dict[str, Any]) -> datetime | None:
    suites = ((commit.get("checkSuites") or {}).get("nodes")) or []
    stamps: list[datetime] = []
    for suite in suites:
        if not isinstance(suite, dict):
            continue
        event = (suite.get("workflowRun") or {}).get("event")
        stamp = _parse_ts(suite.get("createdAt"))
        if event in (None, "pull_request") and stamp is not None:
            stamps.append(stamp)
    return min(stamps) if stamps else None


def _pr_push_timestamp(pr: dict[str, Any], commit: dict[str, Any]) -> datetime | None:
    pushed = _parse_ts(commit.get("pushedDate"))
    if pushed is not None:
        return pushed
    forced = _force_push_timestamp(pr, str(commit.get("oid") or ""))
    if forced is not None:
        return forced
    return _suite_push_timestamp(commit) or _parse_ts(commit.get("committedDate"))


def _record_suite_checks(suite: dict[str, Any], completed_by_name: dict[str, datetime]) -> None:
    for check in ((suite.get("checkRuns") or {}).get("nodes")) or []:
        if not isinstance(check, dict):
            continue
        name = str(check.get("name") or "")
        completed = _parse_ts(check.get("completedAt"))
        if not name or completed is None:
            continue
        prev = completed_by_name.get(name)
        if prev is None or completed > prev:
            completed_by_name[name] = completed


def _completed_checks_by_name(commit: dict[str, Any]) -> dict[str, datetime]:
    completed_by_name: dict[str, datetime] = {}
    for suite in ((commit.get("checkSuites") or {}).get("nodes")) or []:
        if not isinstance(suite, dict):
            continue
        if (suite.get("workflowRun") or {}).get("event") in (None, "pull_request"):
            _record_suite_checks(suite, completed_by_name)
    return completed_by_name


def _pr_verdict_timestamp(commit: dict[str, Any], required_contexts: set[str]) -> datetime | None:
    completed_by_name = _completed_checks_by_name(commit)
    if required_contexts:
        if not required_contexts.issubset(completed_by_name):
            return None
        return max(completed_by_name[name] for name in required_contexts)
    return max(completed_by_name.values()) if completed_by_name else None


def _compute_patch_to_verdict_latencies(
    prs: list[dict[str, Any]], required_contexts: set[str]
) -> list[float]:
    latencies: list[float] = []
    for pr in prs:
        commit_nodes = ((pr.get("commits") or {}).get("nodes")) or []
        if not commit_nodes or not isinstance(commit_nodes[0], dict):
            continue
        commit = commit_nodes[0].get("commit")
        if not isinstance(commit, dict):
            continue
        pushed_at = _pr_push_timestamp(pr, commit)
        verdict_at = _pr_verdict_timestamp(commit, required_contexts)
        if pushed_at is not None and verdict_at is not None and verdict_at >= pushed_at:
            latencies.append((verdict_at - pushed_at).total_seconds())
    return latencies


def _collect_all_job_samples(
    repo: str,
    prs: list[dict[str, Any]],
    main_commits: list[dict[str, Any]],
    workflow_runs: list[dict[str, Any]],
    runner: GhRunner,
) -> dict[tuple[str, str], dict[tuple[str, str, str], datetime]]:
    samples: dict[tuple[str, str], dict[tuple[str, str, str], datetime]] = defaultdict(dict)
    for pr in prs:
        for node in ((pr.get("commits") or {}).get("nodes")) or []:
            commit = node.get("commit") if isinstance(node, dict) else None
            if isinstance(commit, dict):
                _collect_commit_samples(commit, samples)
    for commit in main_commits:
        _collect_commit_samples(commit, samples)
    for head_sha, job in fetch_rerun_attempt_jobs(repo, workflow_runs, runner):
        _add_job_sample(
            samples,
            head_sha,
            str(job.get("name") or ""),
            str(job.get("conclusion") or "").lower(),
            job.get("started_at"),
            job.get("completed_at"),
        )
    return samples


def _build_ci_result(
    workflow_runs: list[dict[str, Any]],
    prs: list[dict[str, Any]],
    samples: dict[tuple[str, str], dict[tuple[str, str, str], datetime]],
    latencies: list[float],
) -> dict[str, Any]:
    flake_rate, flaky_runs, total_job_runs, flake_by_job = _compute_flake_rates(samples)
    latency_median = round(float(statistics.median(latencies)), 1) if latencies else None
    measured = flake_rate is not None or latency_median is not None
    result: dict[str, Any] = {
        "status": "MEASURED" if measured else "NOT_MEASURED",
        "runs_analyzed": len(workflow_runs),
        "shas_analyzed": len({sha for sha, _ in samples}),
        "prs_analyzed": len(prs),
        "flake_rate": flake_rate if flake_rate is not None else "NOT_MEASURED",
        "flaky_runs": flaky_runs,
        "total_job_runs": total_job_runs,
        "flake_rate_by_job": flake_by_job,
        "patch_to_verdict_seconds_median": latency_median if latency_median is not None else "NOT_MEASURED",
        "patch_to_verdict_samples": len(latencies),
    }
    if flake_rate is None:
        result["flake_reason"] = "NOT_MEASURED: no completed CI jobs found via gh"
    if latency_median is None:
        result["latency_reason"] = "NOT_MEASURED: no PR with completed required checks found via gh"
    if not measured:
        result["reason"] = "NOT_MEASURED: no CI runs or PR check verdicts found via gh"
    return result


def measure_ci_verification(
    repo: str | None,
    *,
    run_limit: int = DEFAULT_RUN_LIMIT,
    graphql_limit: int = DEFAULT_GRAPHQL_LIMIT,
    runner: GhRunner = run_gh,
) -> dict[str, Any]:
    if not repo or "/" not in repo:
        return _not_measured("no GitHub remote (remote.origin.url)")
    if runner is run_gh and (repo, run_limit) in _CACHE:
        return _CACHE[(repo, run_limit)]

    runs_payload, runs_err = run_gh_json(["api", f"repos/{repo}/actions/runs?per_page={run_limit}"], runner)
    if runs_err is not None:
        return _not_measured(runs_err)
    workflow_runs = relevant_workflow_runs(runs_payload)

    prs, main_commits, gql_err = fetch_graphql_ci(repo, graphql_limit, runner)
    if gql_err is not None:
        return _not_measured(gql_err)

    required_contexts = fetch_required_contexts(repo, runner)
    samples = _collect_all_job_samples(repo, prs, main_commits, workflow_runs, runner)
    latencies = _compute_patch_to_verdict_latencies(prs, required_contexts)
    result = _build_ci_result(workflow_runs, prs, samples, latencies)
    if runner is run_gh:
        _CACHE[(repo, run_limit)] = result
    return result
