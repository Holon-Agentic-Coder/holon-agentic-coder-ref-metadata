from __future__ import annotations

import json
from collections.abc import Callable, Sequence

import pytest

import check_ready_prs_in_review as ready


def pr(number: int, body: str, draft: bool = False, state: str = "CLEAN") -> dict:
    return {
        "number": number,
        "url": f"u/{number}",
        "body": body,
        "isDraft": draft,
        "mergeable": "MERGEABLE",
        "mergeStateStatus": state,
    }


def item(number: int, status: str, body: str = "## Acceptance\n- [x] a\n") -> dict:
    return {
        "fieldValueByName": {"name": status},
        "content": {
            "number": number,
            "state": "OPEN",
            "body": body,
            "repository": {"name": "holon-agentic-coder", "owner": {"login": "o"}},
            "labels": {"nodes": []},
        },
    }


def stub(pulls: list[dict], items: list[dict]) -> Callable[[Sequence[str]], str]:
    def gh(args: Sequence[str]) -> str:
        if args[0] == "pr":
            return json.dumps(pulls if "holon-agentic-coder" in args[3] else [])
        return json.dumps({"data": {"node": {"items": {"pageInfo": {"hasNextPage": False}, "nodes": items}}}})

    return gh


def run(pulls: list[dict], items: list[dict], capsys: pytest.CaptureFixture[str]) -> tuple[int, list[dict]]:
    code = ready.main(["--json"], gh=stub(pulls, items))
    return code, json.loads(capsys.readouterr().out)


def test_a_ready_pr_with_closes_in_review_and_ticked_boxes_passes(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run([pr(1, "Closes #5")], [item(5, "In review")], capsys)
    assert (code, out) == (0, [])


def test_a_ready_pr_whose_card_is_in_progress_fails(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run([pr(1, "Closes #5")], [item(5, "In progress")], capsys)
    assert code == 1
    assert "not In review" in out[0]["detail"]


def test_an_unticked_acceptance_box_fails(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run([pr(1, "Closes #5")], [item(5, "In review", "## Acceptance\n- [ ] a\n")], capsys)
    assert code == 1
    assert "unticked" in out[0]["detail"]


def test_refs_instead_of_closes_fails(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run([pr(1, "Refs #5")], [item(5, "In review")], capsys)
    assert code == 1
    assert "Refs" in out[0]["detail"]


def test_a_pr_without_a_linked_issue_is_skipped(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run([pr(1, "ledger promotion")], [], capsys)
    assert (code, out) == (0, [])


def test_draft_and_non_clean_prs_are_skipped(capsys: pytest.CaptureFixture[str]) -> None:
    pulls = [pr(1, "Refs #5", draft=True), pr(2, "Refs #5", state="BLOCKED")]
    code, out = run(pulls, [item(5, "In progress")], capsys)
    assert (code, out) == (0, [])
