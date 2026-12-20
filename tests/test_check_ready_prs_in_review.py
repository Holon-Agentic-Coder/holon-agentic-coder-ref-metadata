from __future__ import annotations

import json
from collections.abc import Callable, Sequence

import check_ready_prs_in_review as ready
import pytest


def pr(number: int, body: str, draft: bool = False, state: str = "CLEAN") -> dict:
    return {
        "number": number,
        "url": "https://x/pull/1",
        "body": body,
        "isDraft": draft,
        "mergeable": "MERGEABLE",
        "mergeStateStatus": state,
    }


SECTION = "## Pull request\n\nhttps://x/pull/1\nhead abc123\n\n"
ACCEPTED = "## Acceptance\n- [x] a\n"
PARTIAL = "## Acceptance\n- [x] a\n- [ ] b\n"


def item(number: int, status: str, body: str = SECTION + ACCEPTED) -> dict:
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
        if args[0] == "issue":
            number = int(args[2])
            return json.dumps({"body": next(i["content"]["body"] for i in items if i["content"]["number"] == number)})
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


def test_unticked_boxes_with_a_partial_explanation_and_refs_pass(capsys: pytest.CaptureFixture[str]) -> None:
    body = SECTION + "Partial: 1 of 2 acceptance criteria met\n- b: only verifiable after merge\n\n" + PARTIAL
    code, out = run([pr(1, "Refs #5")], [item(5, "In review", body)], capsys)
    assert (code, out) == (0, [])


def test_legacy_partial_boxes_met_line_remains_accepted(capsys: pytest.CaptureFixture[str]) -> None:
    body = SECTION + "Partial: 1 of 2 boxes met\n- b: only verifiable after merge\n\n" + PARTIAL
    code, out = run([pr(1, "Refs #5")], [item(5, "In review", body)], capsys)
    assert (code, out) == (0, [])


def test_unticked_boxes_without_a_partial_line_fail(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run([pr(1, "Closes #5")], [item(5, "In review", SECTION + PARTIAL)], capsys)
    assert code == 1
    assert "Partial: N of M acceptance criteria met" in out[0]["detail"]


def test_a_partial_line_without_a_reason_per_unmet_box_fails(capsys: pytest.CaptureFixture[str]) -> None:
    body = SECTION + "Partial: 1 of 2 boxes met\n\n" + PARTIAL
    code, out = run([pr(1, "Refs #5")], [item(5, "In review", body)], capsys)
    assert code == 1
    assert "reason" in out[0]["detail"]


def test_refs_without_a_partial_line_fails(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run([pr(1, "Refs #5")], [item(5, "In review")], capsys)
    assert code == 1
    assert "Partial" in out[0]["detail"]


def test_a_missing_pull_request_section_fails(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run([pr(1, "Closes #5")], [item(5, "In review", ACCEPTED)], capsys)
    assert code == 1
    assert "## Pull request" in out[0]["detail"]


def test_a_pr_without_a_linked_issue_is_skipped(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run([pr(1, "ledger promotion")], [], capsys)
    assert (code, out) == (0, [])


def test_draft_and_non_clean_prs_are_skipped(capsys: pytest.CaptureFixture[str]) -> None:
    pulls = [pr(1, "Refs #5", draft=True), pr(2, "Refs #5", state="BLOCKED")]
    code, out = run(pulls, [item(5, "In progress")], capsys)
    assert (code, out) == (0, [])


def test_partial_line_inside_a_sentence_is_accepted() -> None:
    assert ready.PARTIAL_RE.search("https://x/pull/1 (head abc). Partial: 1 of 2 acceptance criteria met.")
    assert ready.PARTIAL_RE.search("https://x/pull/1 (head abc). Partial: 1 of 2 boxes met.")


def test_an_unticked_comment_box_needs_a_partial_explanation_like_a_body_box(
    capsys: pytest.CaptureFixture[str],
) -> None:
    items = [item(5, "In review")]
    items[0]["content"]["comments"] = {"nodes": [{"body": "verification\n- [ ] still open"}]}
    code, out = run([pr(1, "Closes #5")], items, capsys)
    assert code == 1
    assert "Partial" in out[0]["detail"]
    body = SECTION + "Partial: 1 of 2 boxes met\n- comment box: delivered by a follow-up\n\n" + ACCEPTED
    items[0]["content"]["body"] = body
    code, out = run([pr(1, "Refs #5")], items, capsys)
    assert (code, out) == (0, [])


def test_a_child_pr_closes_its_child_and_refs_a_parent_that_needs_no_pull_request_section(
    capsys: pytest.CaptureFixture[str],
) -> None:
    child = item(6, "In review")
    child["content"]["parent"] = {"number": 5, "repository": {"name": "holon-agentic-coder"}}
    parent = item(5, "In progress", "## Acceptance\n- [ ] a (slice: holon-agentic-coder#6)\n")
    parent["content"]["subIssues"] = {
        "nodes": [{"number": 6, "state": "OPEN", "repository": {"name": "holon-agentic-coder"}}]
    }
    code, out = run([pr(1, "Closes #6\nRefs #5")], [parent, child], capsys)
    assert (code, out) == (0, [])


def test_a_child_pr_whose_child_card_is_not_in_review_still_fails(capsys: pytest.CaptureFixture[str]) -> None:
    parent = item(5, "In progress", "## Acceptance\n- [ ] a\n")
    parent["content"]["subIssues"] = {
        "nodes": [{"number": 6, "state": "OPEN", "repository": {"name": "holon-agentic-coder"}}]
    }
    code, out = run([pr(1, "Closes #6\nRefs #5")], [parent, item(6, "In progress")], capsys)
    assert [violation["issue"] for violation in out] == ["holon-agentic-coder#6"]
    assert code == 1
