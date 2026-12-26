from __future__ import annotations

import dataclasses
import json

import check_board_invariants as board
import pytest
import slot_keeper_queue


def card(
    ref: str = "r#1",
    state: str = "OPEN",
    status: str = "Ready",
    labels: tuple[str, ...] = (),
    unticked_acceptance: int = 0,
    pull_request_urls: tuple[str, ...] = (),
    state_reason: str = "",
    unticked_comment_boxes: int = 0,
    parent_ref: str = "",
    child_refs: tuple[str, ...] = (),
    open_child_refs: tuple[str, ...] = (),
    priority: str = "",
) -> board.BoardCard:
    return board.BoardCard(
        ref,
        state,
        status,
        labels,
        unticked_acceptance,
        pull_request_urls,
        state_reason,
        unticked_comment_boxes,
        parent_ref,
        child_refs,
        open_child_refs,
        priority=priority,
    )


def item(number: int, state: str, status: str, labels: list[str], body: str) -> dict:
    return {
        "fieldValueByName": {"name": status},
        "content": {
            "number": number,
            "state": state,
            "body": body,
            "repository": {"name": "r", "owner": {"login": "o"}},
            "labels": {"nodes": [{"name": name} for name in labels]},
        },
    }


def test_a_done_card_with_unticked_acceptance_is_flagged() -> None:
    found = board.violations(
        [card(status="Done", state="CLOSED", unticked_acceptance=2), card(ref="r#2", status="Done", state="CLOSED")]
    )
    assert [(v.rule, v.ref) for v in found] == [("definition-of-done", "r#1"), ("issue-state-board-sync", "r#1")]


def test_a_closed_done_card_with_unverified_acceptance_breaks_state_sync() -> None:
    found = board.violations([card(status="Done", state="CLOSED", unticked_acceptance=1)])
    assert {v.rule for v in found} == {"definition-of-done", "issue-state-board-sync"}


@pytest.mark.parametrize("state_reason", ["NOT_PLANNED", "DUPLICATE"])
def test_an_undelivered_close_in_done_may_keep_unticked_acceptance(state_reason: str) -> None:
    retired = card(
        status="Done", state="CLOSED", state_reason=state_reason, unticked_acceptance=2, unticked_comment_boxes=1
    )
    assert board.violations([retired]) == []


def test_a_completed_close_in_done_with_unticked_acceptance_is_still_flagged() -> None:
    found = board.violations([card(status="Done", state="CLOSED", state_reason="COMPLETED", unticked_acceptance=1)])
    assert [v.rule for v in found] == ["definition-of-done", "issue-state-board-sync"]


def test_an_open_issue_in_done_with_a_stale_not_planned_reason_is_not_exempt() -> None:
    found = board.violations([card(status="Done", state_reason="NOT_PLANNED", unticked_acceptance=1)])
    assert [v.rule for v in found] == ["definition-of-done", "issue-state-board-sync"]


def test_an_open_issue_in_done_breaks_state_sync() -> None:
    assert [v.rule for v in board.violations([card(status="Done")])] == ["issue-state-board-sync"]


def test_a_clean_closed_done_card_passes() -> None:
    assert board.violations([card(status="Done", state="CLOSED")]) == []


def test_a_column_name_label_on_an_open_issue_is_flagged_case_insensitively() -> None:
    found = board.violations(
        [card(labels=("In-Progress", "priority:P1"), priority="P1"), card(ref="r#2", state="CLOSED", labels=("done",))]
    )
    assert [(v.rule, v.ref) for v in found] == [("no-status-labels", "r#1")]


def test_a_closed_completed_issue_with_an_unticked_comment_box_is_flagged() -> None:
    found = board.violations(
        [
            card(state="CLOSED", unticked_comment_boxes=1),
            card(ref="r#2", state="CLOSED", state_reason="NOT_PLANNED", unticked_comment_boxes=1),
            card(ref="r#3", state="OPEN", unticked_comment_boxes=2),
            card(ref="r#4", state="CLOSED"),
        ]
    )
    assert [(v.rule, v.ref) for v in found] == [("closed-issue-comment-acceptance", "r#1")]


def test_card_from_item_counts_unticked_boxes_in_comments_of_both_list_styles() -> None:
    raw = item(7, "CLOSED", "Done", [], "## Acceptance\n- [x] a\n")
    raw["content"]["stateReason"] = "COMPLETED"
    raw["content"]["comments"] = {
        "nodes": [{"body": "audit\n- [ ] one\n1. [ ] two\n- [x] three"}, {"body": "no boxes"}]
    }
    parsed = board.card_from_item(raw)
    assert parsed is not None
    assert (parsed.unticked_acceptance, parsed.unticked_comment_boxes, parsed.state_reason) == (0, 2, "COMPLETED")


def test_fetch_cards_pages_and_parses_acceptance() -> None:
    pages = [
        {
            "node": {
                "items": {
                    "pageInfo": {"hasNextPage": True, "endCursor": "c1"},
                    "nodes": [item(1, "OPEN", "Done", [], "## Acceptance\n\n- [ ] a\n")],
                }
            }
        },
        {
            "node": {
                "items": {
                    "pageInfo": {"hasNextPage": False},
                    "nodes": [{"content": {}}, item(2, "CLOSED", "Done", ["x"], "")],
                }
            }
        },
    ]
    calls: list[list[str]] = []

    def gh(args) -> str:
        calls.append(list(args))
        return json.dumps({"data": pages[len(calls) - 1]})

    cards = board.fetch_cards(gh)
    assert [(c.ref, c.unticked_acceptance) for c in cards] == [("r#1", 1), ("r#2", 0)]
    assert any("after=c1" in arg for arg in calls[1])
    assert not any(arg.startswith("after=") for arg in calls[0])


PR = "https://github.com/o/r/pull/7"


def test_pull_request_urls_come_only_from_the_pull_request_section() -> None:
    body = f"## Pull request\n\n{PR}\nPartial: 1 of 2 boxes met\n\n## Notes\n\nhttps://github.com/o/r/pull/9\n"
    assert board.pull_request_urls(body) == (PR,)


def test_an_open_issue_with_a_merged_partial_pr_and_no_unmet_label_is_flagged() -> None:
    cards = [card(unticked_acceptance=1, pull_request_urls=(PR,))]
    found = board.violations(cards, pr_merged=lambda url: True)
    assert [(v.rule, v.ref) for v in found] == [("partial-merge-unmet-acceptance", "r#1")]


def test_the_unmet_label_an_unmerged_pr_or_ticked_boxes_pass_the_partial_merge_rule() -> None:
    cards = [
        card(unticked_acceptance=1, labels=("unmet-acceptance",), pull_request_urls=(PR,)),
        card(ref="r#2", unticked_acceptance=1, pull_request_urls=(PR,)),
        card(ref="r#3", pull_request_urls=(PR,)),
    ]
    assert board.violations(cards, pr_merged=lambda url: False) == []
    assert [v.ref for v in board.violations(cards, pr_merged=lambda url: True)] == ["r#2"]


def test_main_reports_violations_with_a_failing_exit_code(capsys) -> None:
    payload = {
        "node": {"items": {"pageInfo": {"hasNextPage": False}, "nodes": [item(3, "OPEN", "Ready", ["blocked"], "")]}}
    }
    assert board.main([], gh=lambda args: "[]" if args[0] == "pr" else json.dumps({"data": payload})) == 1
    assert "no-status-labels: r#3" in capsys.readouterr().out


def test_card_from_item_reads_the_parent_and_the_open_and_closed_children() -> None:
    raw = item(10, "OPEN", "In progress", [], "## Acceptance\n- [ ] a (slice: r#11)\n")
    raw["content"]["subIssues"] = {
        "nodes": [
            {"number": 11, "state": "OPEN", "repository": {"name": "r"}},
            {"number": 12, "state": "CLOSED", "repository": {"name": "r"}},
        ]
    }
    child = item(11, "OPEN", "In progress", [], "## Acceptance\n- [ ] a\n")
    child["content"]["parent"] = {"number": 10, "repository": {"name": "r"}}
    parent_card, child_card = board.card_from_item(raw), board.card_from_item(child)
    assert parent_card is not None and child_card is not None
    assert (parent_card.child_refs, parent_card.open_child_refs) == (("r#11", "r#12"), ("r#11",))
    assert (child_card.parent_ref, child_card.child_refs) == ("r#10", ())


def test_a_parent_with_an_open_child_or_an_unticked_box_may_stay_open() -> None:
    cards = [
        card(ref="r#1", child_refs=("r#2", "r#3"), open_child_refs=("r#3",)),
        card(ref="r#4", child_refs=("r#5",), unticked_acceptance=1),
        card(ref="r#6", child_refs=("r#7",), unticked_comment_boxes=1),
    ]
    assert board.violations(cards) == []


def test_a_parent_with_every_child_closed_and_every_box_ticked_must_be_closed() -> None:
    found = board.violations(
        [card(child_refs=("r#2",)), card(ref="r#3", state="CLOSED", status="Done", child_refs=("r#4",))]
    )
    assert [(v.rule, v.ref) for v in found] == [("parent-complete-open", "r#1")]


def test_a_closed_parent_with_an_open_child_is_flagged() -> None:
    parent = card(state="CLOSED", status="Done", child_refs=("r#2",), open_child_refs=("r#2",))
    assert [v.rule for v in board.violations([parent])] == ["open-child-closed-parent"]


def test_the_partial_merge_rule_accepts_both_the_legacy_and_the_parent_shape() -> None:
    legacy = card(ref="r#1", unticked_acceptance=1, pull_request_urls=(PR,))
    parent = card(
        ref="r#2", unticked_acceptance=1, pull_request_urls=(PR,), child_refs=("r#3",), open_child_refs=("r#3",)
    )
    found = board.violations([legacy, parent], pr_merged=lambda url: True)
    assert [(v.rule, v.ref) for v in found] == [("partial-merge-unmet-acceptance", "r#1")]


def test_a_blocked_card_without_a_blocked_section_is_flagged() -> None:
    found = board.violations([board.BoardCard("r#9", "OPEN", "Blocked", (), 0, has_blocked_section=False)])
    assert [violation.rule for violation in found] == ["blocked-card-explains-itself"]


def test_a_blocked_card_with_a_blocked_section_passes_and_the_section_is_read_from_the_body() -> None:
    explained = board.card_from_item(item(1, "OPEN", "Blocked", [], "## Blocked\n\nWaiting on r#2.\n\n## Problem\n"))
    bare = board.card_from_item(item(2, "OPEN", "Blocked", [], "## Problem\n"))
    assert explained is not None and bare is not None
    assert board.violations([explained]) == []
    assert [violation.rule for violation in board.violations([bare])] == ["blocked-card-explains-itself"]


def test_an_item_with_no_status_is_flagged() -> None:
    found = board.violations([card(status=""), card(ref="r#2")])
    assert [(v.rule, v.ref) for v in found] == [("item-without-status", "r#1")]


def test_an_open_issue_whose_priority_label_has_no_matching_priority_field_is_flagged() -> None:
    found = board.violations(
        [
            card(labels=("priority:P1",)),
            card(ref="r#2", labels=("priority:P1",), priority="P2"),
            card(ref="r#3", labels=("priority:P1",), priority="P1"),
            card(ref="r#4", state="CLOSED", status="Done", labels=("priority:P1",)),
        ]
    )
    assert [(v.rule, v.ref) for v in found] == [("item-without-status", "r#1"), ("item-without-status", "r#2")]


def test_card_from_item_reads_the_priority_field_and_skips_archived_items() -> None:
    raw = item(1, "OPEN", "Ready", ["priority:P0"], "")
    raw["priority"] = {"name": "P0"}
    parsed = board.card_from_item(raw)
    assert parsed is not None and parsed.priority == "P0"
    assert board.violations([parsed]) == []
    assert board.card_from_item({**raw, "isArchived": True}) is None


def running(count: int) -> list[board.BoardCard]:
    return [card(ref=f"r#{number}", status="In progress") for number in range(count)]


def test_in_progress_above_the_slot_cap_is_flagged_and_at_the_cap_passes() -> None:
    assert board.violations(running(3), cap=3) == []
    found = board.violations(running(4), cap=3)
    assert [(v.rule, v.ref) for v in found] == [("wip-limit", "board")]


def test_the_default_wip_cap_is_the_slot_cap() -> None:
    cap = slot_keeper_queue.DEFAULT_CAP
    assert board.violations(running(cap)) == []
    assert [v.rule for v in board.violations(running(cap + 1))] == ["wip-limit"]


def waiting_and_running(running_since: str, running_labels: tuple[str, ...] = ()) -> list[board.BoardCard]:
    waiting = dataclasses.replace(card(labels=("unmet-acceptance",)), status_since="2026-01-02T00:00:00Z")
    other = card(ref="r#2", status="In progress", labels=running_labels)
    return [waiting, dataclasses.replace(other, status_since=running_since)]


def test_an_unmet_card_waiting_while_a_later_card_runs_is_flagged() -> None:
    found = board.violations(waiting_and_running("2026-01-03T00:00:00Z"))
    assert [(v.rule, v.ref) for v in found] == [("wip-limit", "r#1")]


def test_an_unmet_card_is_not_overtaken_by_earlier_or_unmet_work() -> None:
    assert board.violations(waiting_and_running("2026-01-01T00:00:00Z")) == []
    assert board.violations(waiting_and_running("2026-01-03T00:00:00Z", ("unmet-acceptance",))) == []


def test_a_parent_with_an_open_child_in_progress_is_flagged() -> None:
    parent = card(status="In progress", child_refs=("r#2",), open_child_refs=("r#2",), unticked_acceptance=1)
    assert [v.rule for v in board.violations([parent])] == ["parent-in-progress"]
    assert board.violations([dataclasses.replace(parent, status="Backlog")]) == []


def test_the_status_time_is_read_from_the_board_item() -> None:
    raw = item(1, "OPEN", "In progress", [], "")
    raw["fieldValueByName"]["updatedAt"] = "2026-01-02T00:00:00Z"
    read = board.card_from_item(raw)
    assert read is not None and read.status_since == "2026-01-02T00:00:00Z"


def hand_fixes(count: int, body: str = "## Hand edit\n") -> list[board.BoardCard]:
    return [
        dataclasses.replace(card(ref=f"holon-agentic-coder#{number}", status="In progress"), body=body)
        for number in range(count)
    ]


def test_up_to_three_hand_fix_cards_of_the_engine_come_on_top_of_the_limit() -> None:
    assert board.violations(running(3) + hand_fixes(3), cap=3) == []
    assert [v.rule for v in board.violations(running(3) + hand_fixes(4), cap=3)] == ["wip-limit"]
    assert [v.rule for v in board.violations(running(3) + hand_fixes(1, "a Hand edit note"), cap=3)] == ["wip-limit"]
    elsewhere = [dataclasses.replace(fix, ref="r#9") for fix in hand_fixes(1)]
    assert [v.rule for v in board.violations(running(3) + elsewhere, cap=3)] == ["wip-limit"]
