import json
from collections.abc import Sequence
from typing import Any

import harness_draft_prs
import pytest
import slot_guard


def _pr(
    number: int = 721,
    *,
    is_draft: bool = True,
    mergeable: str = "MERGEABLE",
    merge_state: str = "CLEAN",
    checks: list[dict[str, Any]] | None = None,
    title: str = "docs(audit): self-improvement audit",
) -> dict[str, Any]:
    return {
        "number": number,
        "title": title,
        "isDraft": is_draft,
        "mergeable": mergeable,
        "mergeStateStatus": merge_state,
        "statusCheckRollup": checks
        if checks is not None
        else [
            {"__typename": "CheckRun", "name": "Analyze (python)", "status": "COMPLETED", "conclusion": "SUCCESS"},
            {
                "__typename": "CheckRun",
                "name": "hygiene (ubuntu-latest)",
                "status": "COMPLETED",
                "conclusion": "SUCCESS",
            },
        ],
    }


def _serve(payload: Any) -> harness_draft_prs.project_cards.GhRunner:
    def gh(args: Sequence[str]) -> str:
        assert args[:4] == ["pr", "list", "--repo", harness_draft_prs.HARNESS_REPO]
        assert "--state" in args and "open" in args
        assert harness_draft_prs.PR_FIELDS in args
        return json.dumps(payload)

    return gh


def test_green_draft_pr_is_flagged_with_passing_check_run_and_status_context() -> None:
    checks = [
        {"__typename": "CheckRun", "status": "COMPLETED", "conclusion": "SUCCESS"},
        {"__typename": "CheckRun", "status": "COMPLETED", "conclusion": "NEUTRAL"},
        {"__typename": "CheckRun", "status": "COMPLETED", "conclusion": "SKIPPED"},
        {"__typename": "StatusContext", "state": "SUCCESS"},
    ]
    drafts = harness_draft_prs.green_draft_prs(_serve([_pr(checks=checks)]))
    assert drafts == [
        harness_draft_prs.DraftPr(
            number=721,
            title="docs(audit): self-improvement audit",
            detail="mergeStateStatus=CLEAN, 4 checks passed",
        )
    ]


@pytest.mark.parametrize(
    "candidate",
    [
        _pr(checks=[{"__typename": "CheckRun", "status": "IN_PROGRESS", "conclusion": ""}]),
        _pr(checks=[{"__typename": "CheckRun", "status": "COMPLETED", "conclusion": "FAILURE"}]),
        _pr(checks=[{"__typename": "StatusContext", "state": "PENDING"}]),
        _pr(checks=[{"__typename": "StatusContext", "state": "FAILURE"}]),
        _pr(is_draft=False),
        _pr(mergeable="CONFLICTING"),
        _pr(checks=[]),
    ],
)
def test_non_qualifying_prs_are_ignored(candidate: dict[str, Any]) -> None:
    assert harness_draft_prs.green_draft_prs(_serve([candidate])) == []


def test_gh_error_is_handled_cleanly_by_slot_guard() -> None:
    def failing_gh(args: Sequence[str]) -> str:
        raise RuntimeError("gh failed")

    with pytest.raises(RuntimeError, match="gh failed"):
        harness_draft_prs.green_draft_prs(failing_gh)

    (finding,) = slot_guard.harness_draft_pr_findings(failing_gh)
    assert finding.key == "harness drafts"
    assert "could not be checked" in finding.text
    assert not finding.known_reason


def test_non_list_payload_raises_value_error_and_is_caught_by_slot_guard() -> None:
    gh = _serve({"error": "unexpected"})
    with pytest.raises(ValueError, match="expected list"):
        harness_draft_prs.green_draft_prs(gh)

    def bad_graphql(_args: Sequence[str]) -> str:
        return json.dumps({"data": {"repository": {"pullRequests": {"nodes": {"error": "unexpected"}}}}})

    (finding,) = slot_guard.harness_draft_pr_findings(bad_graphql)
    assert finding.key == "harness drafts"
    assert "ValueError" in finding.text


def _gql_pr(
    number: int = 721,
    *,
    is_draft: bool = True,
    mergeable: str = "MERGEABLE",
    merge_state: str = "CLEAN",
    checks: list[dict[str, Any]] | None = None,
    threads: list[dict[str, Any]] | None = None,
    title: str = "docs(audit): self-improvement audit",
) -> dict[str, Any]:
    contexts = (
        checks
        if checks is not None
        else [{"__typename": "CheckRun", "name": "Analyze (python)", "status": "COMPLETED", "conclusion": "SUCCESS"}]
    )
    return {
        "number": number,
        "title": title,
        "isDraft": is_draft,
        "mergeable": mergeable,
        "mergeStateStatus": merge_state,
        "commits": {"nodes": [{"commit": {"statusCheckRollup": {"contexts": {"nodes": contexts}}}}]},
        "reviewThreads": {"nodes": threads if threads is not None else []},
    }


def _serve_gql(nodes: Any) -> harness_draft_prs.project_cards.GhRunner:
    def gh(args: Sequence[str]) -> str:
        assert args[:2] == ["api", "graphql"]
        return json.dumps({"data": {"repository": {"pullRequests": {"nodes": nodes}}}})

    return gh


def test_open_pr_alerts_reports_green_draft_failing_ci_and_unresolved_reviews() -> None:
    nodes = [
        _gql_pr(721),
        _gql_pr(
            722,
            is_draft=False,
            title="fix(guard): failing checks",
            checks=[
                {"__typename": "CheckRun", "name": "Analyze (python)", "status": "COMPLETED", "conclusion": "FAILURE"},
                {"__typename": "CheckRun", "name": "timed-out", "status": "COMPLETED", "conclusion": "TIMED_OUT"},
                {"__typename": "CheckRun", "name": "startup", "status": "COMPLETED", "conclusion": "STARTUP_FAILURE"},
                {"__typename": "CheckRun", "name": "action", "status": "COMPLETED", "conclusion": "ACTION_REQUIRED"},
                {"__typename": "StatusContext", "context": "ext-ci", "state": "ERROR"},
                {"__typename": "StatusContext", "context": "ext-fail", "state": "FAILURE"},
            ],
        ),
        _gql_pr(
            723,
            is_draft=False,
            title="feat(watcher): unresolved comments",
            threads=[
                {"isResolved": False, "isOutdated": False},
                {"isResolved": False, "isOutdated": True},
                {"isResolved": True, "isOutdated": False},
            ],
        ),
    ]
    alerts = harness_draft_prs.open_pr_alerts(_serve_gql(nodes))
    assert alerts == [
        harness_draft_prs.PrAlert(
            721, "docs(audit): self-improvement audit", "green-draft", "mergeStateStatus=CLEAN, 1 checks passed"
        ),
        harness_draft_prs.PrAlert(
            722,
            "fix(guard): failing checks",
            "failing-ci",
            "Analyze (python), timed-out, startup, action, ext-ci, ext-fail",
        ),
        harness_draft_prs.PrAlert(
            723, "feat(watcher): unresolved comments", "unresolved-review", "2 unresolved review threads"
        ),
    ]


def test_open_pr_alerts_ignores_passing_and_resolved_non_draft_prs() -> None:
    clean = _gql_pr(724, is_draft=False, threads=[{"isResolved": True, "isOutdated": False}])
    pending = _gql_pr(
        725,
        is_draft=False,
        checks=[
            {"__typename": "CheckRun", "name": "ci", "status": "IN_PROGRESS", "conclusion": ""},
            {"__typename": "StatusContext", "context": "lint", "state": "PENDING"},
        ],
    )
    empty = {
        "number": 726,
        "title": "empty",
        "isDraft": True,
        "mergeable": "MERGEABLE",
        "mergeStateStatus": "BLOCKED",
        "commits": {"nodes": []},
        "reviewThreads": {"nodes": []},
    }
    assert harness_draft_prs.open_pr_alerts(_serve_gql([clean, pending, empty])) == []
