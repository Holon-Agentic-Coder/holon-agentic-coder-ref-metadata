from __future__ import annotations

import json
import subprocess
from typing import Any

from gh_pr_timeline import GhRunner

MAX_RERUN_ATTEMPTS = 10
PR_OR_MAIN_EVENTS = frozenset({"push", "pull_request"})

CI_QUERY = """
query($owner: String!, $name: String!, $limit: Int!) {
  repository(owner: $owner, name: $name) {
    pullRequests(first: $limit, orderBy: {field: UPDATED_AT, direction: DESC}) {
      nodes {
        number
        commits(last: 1) {
          nodes {
            commit {
              oid
              pushedDate
              committedDate
              checkSuites(first: 20) {
                nodes {
                  createdAt
                  workflowRun { event createdAt }
                  checkRuns(first: 100) {
                    nodes { name status conclusion startedAt completedAt }
                  }
                }
              }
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
    defaultBranchRef {
      target {
        ... on Commit {
          history(first: $limit) {
            nodes {
              oid
              pushedDate
              committedDate
              checkSuites(first: 20) {
                nodes {
                  createdAt
                  workflowRun { event createdAt }
                  checkRuns(first: 100) {
                    nodes { name status conclusion startedAt completedAt }
                  }
                }
              }
            }
          }
        }
      }
    }
  }
}
"""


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


def fetch_graphql_ci(
    repo: str, limit: int, runner: GhRunner
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str | None]:
    owner, name = repo.split("/", 1)
    args = [
        "api",
        "graphql",
        "-f",
        f"query={CI_QUERY}",
        "-f",
        f"owner={owner}",
        "-f",
        f"name={name}",
        "-F",
        f"limit={limit}",
    ]
    payload, err = run_gh_json(args, runner)
    if err is not None:
        return [], [], err
    repo_data = ((payload or {}).get("data") or {}).get("repository")
    if not isinstance(repo_data, dict):
        return [], [], "unexpected GraphQL repository payload"
    prs = ((repo_data.get("pullRequests") or {}).get("nodes")) or []
    branch_target = (repo_data.get("defaultBranchRef") or {}).get("target") or {}
    history = (branch_target.get("history") or {}).get("nodes") or []
    return [p for p in prs if isinstance(p, dict)], [c for c in history if isinstance(c, dict)], None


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
