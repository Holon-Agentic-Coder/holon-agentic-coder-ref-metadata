from __future__ import annotations

import json
import subprocess
from typing import Any

from gh_pr_timeline import GhRunner

MAX_RERUN_ATTEMPTS = 10
DEFAULT_GRAPHQL_PAGE_SIZE = 10
DEFAULT_CHECK_SUITES = 20
DEFAULT_CHECK_RUNS = 50
PR_OR_MAIN_EVENTS = frozenset({"push", "pull_request"})

_COMMIT_CHECK_FIELDS = """
  oid
  pushedDate
  committedDate
  checkSuites(first: $suites) {
    nodes {
      createdAt
      workflowRun { event createdAt }
      checkRuns(first: $runs) {
        nodes { name status conclusion startedAt completedAt }
      }
    }
  }
"""

PR_CI_QUERY = (
    """
query($owner: String!, $name: String!, $limit: Int!, $cursor: String, $suites: Int!, $runs: Int!) {
  repository(owner: $owner, name: $name) {
    pullRequests(first: $limit, after: $cursor, orderBy: {field: UPDATED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number
        commits(last: 1) {
          nodes {
            commit {
"""
    + _COMMIT_CHECK_FIELDS
    + """
            }
          }
        }
        timelineItems(last: 10, itemTypes: [HEAD_REF_FORCE_PUSHED_EVENT]) {
          nodes {
            __typename
            ... on HeadRefForcePushedEvent {
              createdAt
              afterCommit { oid }
            }
          }
        }
      }
    }
  }
}
"""
)

MAIN_HISTORY_CI_QUERY = (
    """
query($owner: String!, $name: String!, $limit: Int!, $cursor: String, $suites: Int!, $runs: Int!) {
  repository(owner: $owner, name: $name) {
    defaultBranchRef {
      target {
        ... on Commit {
          history(first: $limit, after: $cursor) {
            pageInfo { hasNextPage endCursor }
            nodes {
"""
    + _COMMIT_CHECK_FIELDS
    + """
            }
          }
        }
      }
    }
  }
}
"""
)


def run_gh_json(args: list[str], runner: GhRunner) -> tuple[Any, str | None]:
    try:
        done = runner(args)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, f"gh unavailable ({exc})"
    if done.returncode != 0:
        detail = (done.stderr or done.stdout).strip().splitlines()
        suffix = f": {detail[-1][:160]}" if detail else ""
        return None, f"gh exited {done.returncode}{suffix}"
    try:
        return json.loads(done.stdout), None
    except ValueError as exc:
        return None, f"gh returned invalid JSON ({exc})"


def fetch_required_contexts(repo: str, runner: GhRunner) -> set[str]:
    payload, err = run_gh_json(["api", f"repos/{repo}/rules/branches/main"], runner)
    if err is not None or not isinstance(payload, list):
        return set()
    contexts: set[str] = set()
    for rule in payload:
        if not isinstance(rule, dict) or rule.get("type") != "required_status_checks":
            continue
        checks = (rule.get("parameters") or {}).get("required_status_checks") or []
        for check in checks:
            ctx = check.get("context") if isinstance(check, dict) else None
            if isinstance(ctx, str) and ctx:
                contexts.add(ctx)
    return contexts


def relevant_workflow_runs(payload: Any) -> list[dict[str, Any]]:
    if not isinstance(payload, dict):
        return []
    runs = payload.get("workflow_runs")
    if not isinstance(runs, list):
        return []
    relevant: list[dict[str, Any]] = []
    for run in runs:
        if not isinstance(run, dict):
            continue
        event = str(run.get("event") or "")
        if event not in PR_OR_MAIN_EVENTS:
            continue
        if event == "push" and run.get("head_branch") != "main":
            continue
        relevant.append(run)
    return relevant


def _graphql_page(
    query: str,
    owner: str,
    name: str,
    page_limit: int,
    cursor: str | None,
    suites: int,
    runs: int,
    runner: GhRunner,
) -> tuple[dict[str, Any] | None, str | None]:
    args = [
        "api",
        "graphql",
        "-f",
        f"query={query}",
        "-f",
        f"owner={owner}",
        "-f",
        f"name={name}",
        "-F",
        f"limit={page_limit}",
        "-F",
        f"suites={suites}",
        "-F",
        f"runs={runs}",
    ]
    if cursor is not None:
        args.extend(["-f", f"cursor={cursor}"])
    payload, err = run_gh_json(args, runner)
    if err is not None:
        return None, err
    repo_data = ((payload or {}).get("data") or {}).get("repository")
    if not isinstance(repo_data, dict):
        return None, "unexpected GraphQL repository payload"
    return repo_data, None


def _is_resource_limit_error(err: str) -> bool:
    lowered = err.lower()
    return "resource limits" in lowered or "exceeded" in lowered


def _shrink_limits_on_resource_error(
    err: str, batch: int, suite_limit: int, run_limit: int
) -> tuple[int, int, int] | None:
    if not _is_resource_limit_error(err):
        return None
    if batch > 1:
        return max(1, batch // 2), suite_limit, run_limit
    if suite_limit > 10 or run_limit > 25:
        return batch, max(10, suite_limit // 2), max(25, run_limit // 2)
    return None


def _fetch_paginated_connection(
    query: str,
    owner: str,
    name: str,
    limit: int,
    extract_connection: Any,
    runner: GhRunner,
    *,
    page_size: int = DEFAULT_GRAPHQL_PAGE_SIZE,
    suites: int = DEFAULT_CHECK_SUITES,
    runs: int = DEFAULT_CHECK_RUNS,
) -> tuple[list[dict[str, Any]], str | None]:
    collected: list[dict[str, Any]] = []
    cursor: str | None = None
    batch = max(1, min(limit, page_size))
    suite_limit, run_limit = suites, runs
    while len(collected) < limit:
        remaining = limit - len(collected)
        repo_data, err = _graphql_page(
            query, owner, name, min(batch, remaining), cursor, suite_limit, run_limit, runner
        )
        if err is not None:
            shrunk = _shrink_limits_on_resource_error(err, batch, suite_limit, run_limit)
            if shrunk is None:
                return [], err
            batch, suite_limit, run_limit = shrunk
            continue
        conn = extract_connection(repo_data) or {}
        nodes = [node for node in (conn.get("nodes") or []) if isinstance(node, dict)]
        collected.extend(nodes)
        page_info = conn.get("pageInfo") or {}
        end_cursor = page_info.get("endCursor")
        if not page_info.get("hasNextPage") or not isinstance(end_cursor, str) or not end_cursor or not nodes:
            break
        cursor = end_cursor
    return collected[:limit], None


def fetch_graphql_ci(
    repo: str,
    limit: int,
    runner: GhRunner,
    *,
    page_size: int = DEFAULT_GRAPHQL_PAGE_SIZE,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str | None]:
    owner, name = repo.split("/", 1)
    prs, pr_err = _fetch_paginated_connection(
        PR_CI_QUERY,
        owner,
        name,
        limit,
        lambda repo_data: repo_data.get("pullRequests"),
        runner,
        page_size=page_size,
    )
    if pr_err is not None:
        return [], [], pr_err
    history, main_err = _fetch_paginated_connection(
        MAIN_HISTORY_CI_QUERY,
        owner,
        name,
        limit,
        lambda repo_data: ((repo_data.get("defaultBranchRef") or {}).get("target") or {}).get("history"),
        runner,
        page_size=page_size,
    )
    if main_err is not None:
        return [], [], main_err
    return prs, history, None


def fetch_rerun_attempt_jobs(
    repo: str, workflow_runs: list[dict[str, Any]], runner: GhRunner
) -> list[tuple[str, dict[str, Any]]]:
    observed: list[tuple[str, dict[str, Any]]] = []
    for run in workflow_runs:
        attempt_count = run.get("run_attempt")
        run_id = run.get("id")
        head_sha = str(run.get("head_sha") or "")
        if not isinstance(attempt_count, int) or attempt_count <= 1 or not run_id or not head_sha:
            continue
        for attempt in range(1, min(attempt_count, MAX_RERUN_ATTEMPTS) + 1):
            payload, err = run_gh_json(
                ["api", f"repos/{repo}/actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100"],
                runner,
            )
            if err is not None or not isinstance(payload, dict):
                continue
            for job in payload.get("jobs") or []:
                if isinstance(job, dict):
                    observed.append((head_sha, job))
    return observed
