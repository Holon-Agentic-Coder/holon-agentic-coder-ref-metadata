from __future__ import annotations

import json

import check_board_invariants as board


def card(
    ref: str = "r#1",
    state: str = "OPEN",
    status: str = "Ready",
    labels: tuple[str, ...] = (),
    unticked_acceptance: int = 0,
) -> board.BoardCard:
    return board.BoardCard(ref, state, status, labels, unticked_acceptance)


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


def test_an_open_issue_in_done_breaks_state_sync() -> None:
    assert [v.rule for v in board.violations([card(status="Done")])] == ["issue-state-board-sync"]


def test_a_clean_closed_done_card_passes() -> None:
    assert board.violations([card(status="Done", state="CLOSED")]) == []


def test_a_column_name_label_on_an_open_issue_is_flagged_case_insensitively() -> None:
    found = board.violations(
        [card(labels=("In-Progress", "priority:P1")), card(ref="r#2", state="CLOSED", labels=("done",))]
    )
    assert [(v.rule, v.ref) for v in found] == [("no-status-labels", "r#1")]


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


def test_main_reports_violations_with_a_failing_exit_code(capsys) -> None:
    payload = {
        "node": {"items": {"pageInfo": {"hasNextPage": False}, "nodes": [item(3, "OPEN", "Ready", ["blocked"], "")]}}
    }
    assert board.main([], gh=lambda args: json.dumps({"data": payload})) == 1
    assert "no-status-labels: r#3" in capsys.readouterr().out
