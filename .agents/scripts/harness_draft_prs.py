from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import project_cards

HARNESS_OWNER = "Holon-Agentic-Coder"
HARNESS_NAME = "holon-agentic-coder-ref-metadata"
HARNESS_REPO = f"{HARNESS_OWNER}/{HARNESS_NAME}"
PR_FIELDS = "number,title,isDraft,mergeable,mergeStateStatus,statusCheckRollup"
PASSING_CONCLUSIONS = frozenset({"SUCCESS", "NEUTRAL", "SKIPPED"})
FAILING_CONCLUSIONS = frozenset({"FAILURE", "TIMED_OUT", "STARTUP_FAILURE", "ACTION_REQUIRED"})
FAILING_STATES = frozenset({"FAILURE", "ERROR"})
OPEN_PRS_QUERY = (
    "query($owner: String!, $name: String!) { repository(owner: $owner, name: $name) { "
    "pullRequests(states: OPEN, first: 100) { nodes { "
    "number title isDraft mergeable mergeStateStatus "
    "commits(last: 1) { nodes { commit { statusCheckRollup { contexts(first: 100) { nodes { "
    "__typename ... on CheckRun { name status conclusion } ... on StatusContext { context state } "
    "} } } } } } "
    "reviewThreads(first: 100) { nodes { isResolved isOutdated } } "
    "} } } }"
)


@dataclass(frozen=True)
class DraftPr:
    number: int
    title: str
    detail: str


@dataclass(frozen=True)
class PrAlert:
    number: int
    title: str
    kind: str
    detail: str


def _check_passed(check: object) -> bool:
    if not isinstance(check, dict):
        return False
    kind = check.get("__typename")
    if kind == "CheckRun" or (kind is None and "status" in check):
        return check.get("status") == "COMPLETED" and check.get("conclusion") in PASSING_CONCLUSIONS
    if kind == "StatusContext" or (kind is None and "state" in check):
        return check.get("state") == "SUCCESS"
    return False


def _failing_check_label(check: object) -> str:
    if not isinstance(check, dict):
        return ""
    kind = check.get("__typename")
    if kind == "CheckRun" or (kind is None and "status" in check):
        conclusion = check.get("conclusion")
        if check.get("status") == "COMPLETED" and conclusion in FAILING_CONCLUSIONS:
            return str(check.get("name") or conclusion)
    if kind == "StatusContext" or (kind is None and "state" in check):
        state = check.get("state")
        if state in FAILING_STATES:
            return str(check.get("context") or check.get("name") or state)
    return ""


def _rollup_contexts(pr: dict[str, Any]) -> list[object]:
    commits = ((pr.get("commits") or {}).get("nodes")) or []
    if not commits:
        return []
    rollup = ((commits[-1].get("commit") or {}).get("statusCheckRollup")) or {}
    contexts = (rollup.get("contexts") or {}).get("nodes")
    return contexts if isinstance(contexts, list) else []


def _unresolved_thread_count(pr: dict[str, Any]) -> int:
    threads = ((pr.get("reviewThreads") or {}).get("nodes")) or []
    return sum(isinstance(thread, dict) and thread.get("isResolved") is False for thread in threads)


def _alerts_for_pr(pr: object) -> list[PrAlert]:
    if not isinstance(pr, dict):
        return []
    number = int(pr["number"])
    title = str(pr.get("title") or "")
    checks = _rollup_contexts(pr)
    alerts: list[PrAlert] = []
    if (
        pr.get("isDraft") is True
        and pr.get("mergeable") == "MERGEABLE"
        and checks
        and all(_check_passed(check) for check in checks)
    ):
        state = pr.get("mergeStateStatus") or "unknown"
        detail = f"mergeStateStatus={state}, {len(checks)} checks passed"
        alerts.append(PrAlert(number, title, "green-draft", detail))
    failing = [label for check in checks if (label := _failing_check_label(check))]
    if failing:
        alerts.append(PrAlert(number, title, "failing-ci", ", ".join(failing)))
    unresolved = _unresolved_thread_count(pr)
    if unresolved:
        noun = "thread" if unresolved == 1 else "threads"
        alerts.append(PrAlert(number, title, "unresolved-review", f"{unresolved} unresolved review {noun}"))
    return alerts


def open_pr_alerts(gh: project_cards.GhRunner = project_cards.run_gh) -> list[PrAlert]:
    data = project_cards.graphql(gh, OPEN_PRS_QUERY, owner=HARNESS_OWNER, name=HARNESS_NAME)
    nodes = (((data.get("repository") or {}).get("pullRequests")) or {}).get("nodes")
    if not isinstance(nodes, list):
        raise ValueError(f"expected list of PRs from graphql, got {type(nodes).__name__}")
    return [alert for pr in nodes for alert in _alerts_for_pr(pr)]


def _is_green_draft(pr: object) -> bool:
    if not isinstance(pr, dict):
        return False
    if pr.get("isDraft") is not True or pr.get("mergeable") != "MERGEABLE":
        return False
    checks = pr.get("statusCheckRollup")
    return isinstance(checks, list) and bool(checks) and all(_check_passed(check) for check in checks)


def _draft_pr(pr: dict[str, Any]) -> DraftPr:
    checks = pr["statusCheckRollup"]
    state = pr.get("mergeStateStatus") or "unknown"
    detail = f"mergeStateStatus={state}, {len(checks)} checks passed"
    return DraftPr(number=int(pr["number"]), title=str(pr.get("title") or ""), detail=detail)


def green_draft_prs(gh: project_cards.GhRunner = project_cards.run_gh) -> list[DraftPr]:
    raw = gh(["pr", "list", "--repo", HARNESS_REPO, "--state", "open", "--json", PR_FIELDS])
    payload = json.loads(raw)
    if not isinstance(payload, list):
        raise ValueError(f"expected list of PRs from gh pr list, got {type(payload).__name__}")
    return [_draft_pr(pr) for pr in payload if _is_green_draft(pr)]
