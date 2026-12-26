from __future__ import annotations

import heapq
import json
import subprocess
import time
from collections.abc import Callable, Sequence
from typing import Any

from main_ci_check_model import (
    API_FALLBACK_ERRORS,
    CHECK_RUN_PAGE_SIZE,
    FAIL_CONCLUSIONS,
    GREEN,
    MAX_CHECK_RUN_PAGES,
    MERGE_GROUP_EVENT,
    PENDING,
    POLL_SECONDS,
    PRE_STEP_CAPACITY_CONCLUSIONS,
    RED,
    WORKFLOW_JOB_ID_PATTERN,
    WORKFLOW_RUN_ID_PATTERN,
    Api,
    CapacityCancel,
    CommitCi,
    MainCiVerdict,
    MergedPr,
)


def gh_api(path: str) -> Any:
    return json.loads(subprocess.check_output(["gh", "api", path], text=True))


def _commit_meta(api: Api, repo: str, sha: str) -> tuple[set[str], str]:
    data = api(f"repos/{repo}/commits/{sha}")
    parents = {p["sha"] for p in (data.get("parents") or ()) if isinstance(p, dict) and p.get("sha")}
    committer = ((data.get("commit") or {}).get("committer") or {}).get("date") or ""
    return parents, str(committer)


def _order_tie_group(api: Api, repo: str, group: list[MergedPr]) -> list[MergedPr]:
    if len(group) < 2:
        return group
    meta = {pr.sha: _commit_meta(api, repo, pr.sha) for pr in group}
    by_sha = {pr.sha: pr for pr in group}
    sort_key = {pr.sha: (meta[pr.sha][1], pr.number) for pr in group}
    children, indegree = _tie_graph(group, meta)
    shas = _topological_shas(children, indegree, sort_key)
    ordered = [by_sha[sha] for sha in shas]
    if len(ordered) < len(group):
        seen = set(shas)
        ordered.extend(sorted((pr for pr in group if pr.sha not in seen), key=lambda pr: sort_key[pr.sha]))
    return ordered


def _tie_graph(
    group: list[MergedPr], meta: dict[str, tuple[set[str], str]]
) -> tuple[dict[str, list[str]], dict[str, int]]:
    children: dict[str, list[str]] = {pr.sha: [] for pr in group}
    indegree: dict[str, int] = {pr.sha: 0 for pr in group}
    for pr in group:
        for parent in meta[pr.sha][0]:
            if parent in children and parent != pr.sha:
                children[parent].append(pr.sha)
                indegree[pr.sha] += 1
    return children, indegree


def _topological_shas(
    children: dict[str, list[str]], indegree: dict[str, int], sort_key: dict[str, tuple[str, int]]
) -> list[str]:
    heap = [(sort_key[sha], sha) for sha, deg in indegree.items() if deg == 0]
    heapq.heapify(heap)
    ordered: list[str] = []
    while heap:
        _, sha = heapq.heappop(heap)
        ordered.append(sha)
        for child in children[sha]:
            indegree[child] -= 1
            if indegree[child] == 0:
                heapq.heappush(heap, (sort_key[child], child))
    return ordered


def merged_prs(api: Api, repo: str, numbers: Sequence[int]) -> list[MergedPr]:
    found = []
    for number in numbers:
        data = api(f"repos/{repo}/pulls/{number}")
        if not data.get("merged_at") or not data.get("merge_commit_sha"):
            raise SystemExit(f"main_ci_check: PR #{number} on {repo} is not merged")
        head = (data.get("head") or {}).get("sha") or ""
        found.append(MergedPr(number, data["merge_commit_sha"], data["merged_at"], head))
    ordered: list[MergedPr] = []
    by_time = sorted(found, key=lambda pr: pr.merged_at)
    idx = 0
    while idx < len(by_time):
        end = idx + 1
        while end < len(by_time) and by_time[end].merged_at == by_time[idx].merged_at:
            end += 1
        ordered.extend(_order_tie_group(api, repo, by_time[idx:end]))
        idx = end
    return ordered


def classify(check_runs: Sequence[dict[str, Any]]) -> tuple[str, tuple[str, ...]]:
    failing = tuple(sorted({run["name"] for run in check_runs if (run.get("conclusion") or "") in FAIL_CONCLUSIONS}))
    if failing:
        return RED, failing
    if not check_runs or any(run.get("status") != "completed" for run in check_runs):
        return PENDING, ()
    return GREEN, ()


def _all_check_runs(api: Api, repo: str, sha: str) -> list[dict[str, Any]]:
    base = f"repos/{repo}/commits/{sha}/check-runs?per_page={CHECK_RUN_PAGE_SIZE}"
    collected: list[dict[str, Any]] = []
    for page in range(1, MAX_CHECK_RUN_PAGES + 1):
        path = base if page == 1 else f"{base}&page={page}"
        batch = (api(path) or {}).get("check_runs") or []
        collected.extend(batch)
        if len(batch) < CHECK_RUN_PAGE_SIZE:
            break
    return collected


def _workflow_run_id(check_run: dict[str, Any]) -> str | None:
    for field in ("html_url", "details_url"):
        url = check_run.get(field)
        if isinstance(url, str):
            matched = WORKFLOW_RUN_ID_PATTERN.search(url)
            if matched:
                return matched.group(1)
    return None


def _workflow_job_id(check_run: dict[str, Any]) -> str | None:
    for field in ("html_url", "details_url"):
        url = check_run.get(field)
        if isinstance(url, str):
            matched = WORKFLOW_JOB_ID_PATTERN.search(url)
            if matched:
                return matched.group(1)
    run_id = check_run.get("id")
    if not isinstance(run_id, bool) and isinstance(run_id, int) and run_id > 0:
        return str(run_id)
    return None


def _workflow_run_events(api: Api, repo: str, check_runs: Sequence[dict[str, Any]]) -> dict[str, str]:
    run_ids = {rid for run in check_runs if (rid := _workflow_run_id(run)) is not None}
    events: dict[str, str] = {}
    for run_id in sorted(run_ids):
        try:
            payload = api(f"repos/{repo}/actions/runs/{run_id}")
        except API_FALLBACK_ERRORS:
            return {}
        if not isinstance(payload, dict):
            return {}
        events[run_id] = str(payload.get("event") or "")
    return events


def _runs_of_event(check_runs: Sequence[dict[str, Any]], events: dict[str, str], event: str) -> list[dict[str, Any]]:
    return [run for run in check_runs if events.get(_workflow_run_id(run) or "", "") == event]


def _without_schedule_runs(check_runs: list[dict[str, Any]], events: dict[str, str]) -> list[dict[str, Any]]:
    kept = [run for run in check_runs if events.get(_workflow_run_id(run) or "", "") != "schedule"]
    return kept or check_runs


def _merge_queue_green(check_runs: Sequence[dict[str, Any]], events: dict[str, str]) -> bool:
    queue_runs = _runs_of_event(check_runs, events, MERGE_GROUP_EVENT)
    return bool(queue_runs) and classify(queue_runs)[0] == GREEN


def _is_pre_step_capacity_cancel(api: Api, repo: str, check_run: dict[str, Any]) -> bool:
    if (check_run.get("conclusion") or "") not in PRE_STEP_CAPACITY_CONCLUSIONS:
        return False
    if _workflow_run_id(check_run) is None:
        return False
    job_id = _workflow_job_id(check_run)
    if job_id is None:
        return False
    try:
        job = api(f"repos/{repo}/actions/jobs/{job_id}")
    except API_FALLBACK_ERRORS:
        return False
    if not isinstance(job, dict):
        return False
    return not job.get("runner_name") and not job.get("steps")


def _normalize_capacity_cancels(
    api: Api, repo: str, check_runs: Sequence[dict[str, Any]]
) -> tuple[list[dict[str, Any]], tuple[CapacityCancel, ...]]:
    normalized: list[dict[str, Any]] = []
    cancelled: list[CapacityCancel] = []
    for run in check_runs:
        if _is_pre_step_capacity_cancel(api, repo, run):
            normalized.append({**run, "status": "queued", "conclusion": None})
            cancelled.append(
                CapacityCancel(str(run.get("name")), str(_workflow_run_id(run)), str(_workflow_job_id(run)))
            )
        else:
            normalized.append(run)
    return normalized, tuple(sorted(cancelled))


def _latest_by_suite_and_name(check_runs: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    keyed: dict[tuple[str, str], dict[str, Any]] = {}
    unkeyed: list[dict[str, Any]] = []
    for run in check_runs:
        run_id = run.get("id")
        suite_id = (run.get("check_suite") or {}).get("id") if isinstance(run.get("check_suite"), dict) else None
        scope = suite_id if suite_id is not None else _workflow_run_id(run)
        name = run.get("name")
        if scope is None or not isinstance(run_id, int) or isinstance(run_id, bool) or not isinstance(name, str):
            unkeyed.append(run)
            continue
        key = (str(scope), name)
        prev = keyed.get(key)
        if prev is None or run_id > prev["id"]:
            keyed[key] = run
    return [*unkeyed, *keyed.values()]


def _only_queued_remain(check_runs: Sequence[dict[str, Any]]) -> bool:
    unfinished = [run for run in check_runs if run.get("status") != "completed"]
    return bool(unfinished) and all(run.get("status") == "queued" for run in unfinished)


def _failing_runs(check_runs: Sequence[dict[str, Any]]) -> tuple[str, ...]:
    failed = [run for run in check_runs if (run.get("conclusion") or "") in FAIL_CONCLUSIONS]
    return tuple(sorted({f"{run['name']} (run {_workflow_run_id(run) or 'unknown'})" for run in failed}))


def commit_ci(api: Api, repo: str, sha: str) -> CommitCi:
    runs = _latest_by_suite_and_name(_all_check_runs(api, repo, sha))
    events = _workflow_run_events(api, repo, runs)
    relevant = _without_schedule_runs(runs, events)
    normalized, capacity_cancelled = _normalize_capacity_cancels(api, repo, relevant)
    state, failing = classify(normalized)
    return CommitCi(
        sha,
        state,
        failing,
        has_runs=bool(normalized),
        capacity_cancelled=capacity_cancelled if state == PENDING else (),
        queued_only=state == PENDING and _only_queued_remain(normalized),
        merge_queue_green=state == PENDING and _merge_queue_green(normalized, events),
        failing_runs=_failing_runs(normalized),
    )


def settled_ci(
    api: Api,
    repo: str,
    sha: str,
    timeout: float,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    settle_on_capacity_cancel: bool = False,
    settle_on_queued_only: bool = False,
    settle_on_merge_queue_green: bool = False,
) -> CommitCi:
    deadline = clock() + timeout
    while True:
        result = commit_ci(api, repo, sha)
        if result.state != PENDING or clock() >= deadline:
            return result
        if settle_on_capacity_cancel and result.capacity_cancelled:
            return result
        if settle_on_queued_only and result.queued_only:
            return result
        if settle_on_merge_queue_green and result.merge_queue_green:
            return result
        sleep(POLL_SECONDS)


def parent_sha(api: Api, repo: str, sha: str) -> str:
    return api(f"repos/{repo}/commits/{sha}")["parents"][0]["sha"]


def verify(api: Api, repo: str, numbers: Sequence[int], timeout: float, **waits: Any) -> MainCiVerdict:
    return verify_sweep(api, repo, merged_prs(api, repo, numbers), timeout, **waits)


def verify_sweep(api: Api, repo: str, sweep: Sequence[MergedPr], timeout: float, **waits: Any) -> MainCiVerdict:
    head = settled_ci(api, repo, sweep[-1].sha, timeout, settle_on_capacity_cancel=True, **waits)
    if head.state != RED:
        return MainCiVerdict(head.state, head)
    base = settled_ci(api, repo, parent_sha(api, repo, sweep[0].sha), timeout, **waits)
    if base.state == RED and set(head.failing) <= set(base.failing):
        return MainCiVerdict(RED, head, base_red=True)
    for merged in sweep:
        if merged.sha == sweep[-1].sha:
            return MainCiVerdict(RED, head, breaking=merged)
        probe = commit_ci(api, repo, merged.sha)
        if not probe.has_runs:
            continue
        settled = settled_ci(api, repo, merged.sha, timeout, **waits) if probe.state == PENDING else probe
        if settled.state == RED:
            return MainCiVerdict(RED, head, breaking=merged)
    return MainCiVerdict(RED, head, breaking=sweep[-1])
