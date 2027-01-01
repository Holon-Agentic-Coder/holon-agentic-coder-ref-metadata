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

    (finding,) = slot_guard.harness_draft_pr_findings(gh)
    assert finding.key == "harness drafts"
    assert "ValueError" in finding.text
