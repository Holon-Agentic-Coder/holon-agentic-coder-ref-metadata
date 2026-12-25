from __future__ import annotations

import json
from collections.abc import Sequence

import board_dependencies as dependencies
import check_board_invariants as board
import pytest

HAC = "holon-agentic-coder"
URL = f"https://github.com/Holon-Agentic-Coder/{HAC}"
BLOCKED = f"## Blocked\n\nBlocked by {URL}/issues/2 (PR {URL}/pull/20) since 2026-12-25T11:00:00Z: same file.\n"
BLOCKS = "## Dependencies\nBlocks: hac#1 (and PR #10)\n"


def pull_block(blocked_by: str = "nothing", blocks: str = "nothing") -> str:
    return (
        "text\n<!-- dependencies:start -->\n## Dependencies\n"
        f"Blocked by: {blocked_by}\nBlocks: {blocks}\n<!-- dependencies:end -->\n"
    )


def issues(
    blocked_body: str = BLOCKED, blocker_body: str = BLOCKS, relation: tuple[str, ...] = (f"{HAC}#2",)
) -> list[dependencies.Issue]:
    return [
        dependencies.Issue(f"{HAC}#1", "OPEN", blocked_body, relation),
        dependencies.Issue(f"{HAC}#2", "OPEN", blocker_body),
    ]


def pulls(blocked: str | None = None, blocker: str | None = None) -> list[dependencies.PullRequest]:
    return [
        dependencies.PullRequest(
            f"{HAC}#10", pull_block(f"{URL}/pull/20 (hac#2): same file") if blocked is None else blocked, (f"{HAC}#1",)
        ),
        dependencies.PullRequest(
            f"{HAC}#20",
            pull_block(blocks=f"{URL}/issues/1 (hac#1, with PR #10)") if blocker is None else blocker,
            (f"{HAC}#2",),
        ),
    ]


def details(found: list[tuple[str, str]]) -> str:
    return "\n".join(f"{ref}: {detail}" for ref, detail in found)


def test_a_blocker_recorded_on_both_issues_and_both_pull_requests_passes() -> None:
    assert dependencies.dependency_findings(issues(), pulls()) == []


@pytest.mark.parametrize(
    ("blocked_issues", "blocked_pulls", "expected"),
    [
        (issues(), pulls(blocked="no section"), "has no Dependencies section"),
        (issues(), pulls(blocked=pull_block()), "says it is blocked by nothing"),
        (issues(), pulls(blocked=pull_block("hac#3: other")), "does not name holon-agentic-coder#2"),
        (issues(blocked_body="## Problem\n"), pulls(), "no live '## Blocked' entry"),
        (issues(relation=()), pulls(), "without a GitHub 'blocked by' relation"),
        (issues(blocked_body="", relation=()), pulls(), "which the issue does not name"),
        (issues(blocker_body=""), pulls(), "blocker holon-agentic-coder#2 has no '## Dependencies' line"),
        (issues(), pulls(blocker=pull_block()), "blocker PR holon-agentic-coder#20 does not name"),
    ],
)
def test_a_one_sided_or_missing_record_is_flagged(blocked_issues, blocked_pulls, expected: str) -> None:
    assert expected in details(dependencies.dependency_findings(blocked_issues, blocked_pulls))


def test_a_struck_entry_is_history_and_a_claim_to_block_an_unblocked_card_is_stale() -> None:
    cleared = "## Blocked\n\n~~Blocked by hac#2 since 2026-12-25T11:00:00Z: same file.~~ Cleared: PR #20 merged.\n"
    found = dependencies.dependency_findings(
        issues(blocked_body=cleared, relation=()), pulls(blocked=pull_block(), blocker=pull_block())
    )
    assert found == [(f"{HAC}#2", f"says it blocks {HAC}#1, which is not blocked by {HAC}#2")]


def test_a_blocker_that_no_work_can_link_still_needs_an_entry_on_the_pull_request() -> None:
    body = "## Blocked\n\nWaits for the maintainer decision on the route.\n"
    found = dependencies.dependency_findings(
        [dependencies.Issue(f"{HAC}#1", "OPEN", body)],
        [dependencies.PullRequest(f"{HAC}#10", pull_block(), (f"{HAC}#1",))],
    )
    assert "says it is blocked by nothing" in details(found)


@pytest.mark.parametrize("marker", ["- ", "1. "])
def test_a_struck_list_entry_is_history_whatever_its_list_marker(marker: str) -> None:
    body = f"## Blocked\n\n{marker}~~Blocked by hac#2: same file.~~ Cleared: PR #20 merged.\n"
    found = dependencies.dependency_findings(
        issues(blocked_body=body, blocker_body="", relation=()), pulls(blocked=pull_block(), blocker=pull_block())
    )
    assert found == []


def test_an_entry_written_as_free_text_counts_as_an_entry_on_the_issue() -> None:
    body = "## Blocked\n\nThe merge part changes a file of an open pull request.\n"
    found = dependencies.dependency_findings(issues(blocked_body=body), pulls())
    assert "no live '## Blocked' entry" not in details(found)
    assert "which the issue does not name" not in details(found)


def test_a_reference_only_pull_request_links_the_slice_and_not_its_parent() -> None:
    cards = {
        f"{HAC}#1": dependencies.Issue(f"{HAC}#1", "OPEN", child_refs=(f"{HAC}#2",)),
        f"{HAC}#2": dependencies.Issue(f"{HAC}#2", "OPEN"),
    }
    pull = dependencies.PullRequest(f"{HAC}#10", "Refs #2 <!-- holon-closes:2 -->\nRefs #1\n")
    assert dependencies.linked_issues(pull, cards) == {f"{HAC}#2"}


def test_the_board_check_reports_the_dependency_rule_only_when_given_the_open_pull_requests() -> None:
    cards = [board.BoardCard(f"{HAC}#1", "OPEN", "Ready", (), 0, body="", blocked_by=(f"{HAC}#2",))]
    assert board.violations(cards) == []
    assert {violation.rule for violation in board.violations(cards, open_pulls=[])} == {"dependencies-on-issue-and-pr"}


def test_open_pull_requests_are_read_from_the_three_repositories() -> None:
    asked = []

    def gh(args: Sequence[str]) -> str:
        asked.append(args[3])
        node = {"number": 7, "body": "b", "closingIssuesReferences": [{"number": 3, "repository": {"name": "r"}}]}
        return json.dumps([node])

    found = dependencies.fetch_open_pull_requests(gh)
    assert [name.split("/")[1] for name in asked] == list(dependencies.REPOSITORIES)
    assert found[0] == dependencies.PullRequest("holon-agentic-coder#7", "b", ("r#3",))
