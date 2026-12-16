from __future__ import annotations

import flow_card
import project_cards
import pytest
from fake_project_gh import FakeProjectGh

ISSUE = "holon-agentic-coder-ref-metadata#7"


def _gh() -> FakeProjectGh:
    gh = FakeProjectGh()
    gh.add_issue("holon-agentic-coder-ref-metadata", 7)
    return gh


def test_claim_sets_in_progress_host_and_lease() -> None:
    gh = _gh()
    assert flow_card.claim_card(gh, ISSUE, "mac-1", "2026-12-17T10:00:00Z")
    values = gh.field_values["ITEM_holon-agentic-coder-ref-metadata_7"]
    assert values == {"Status": "In progress", "Host": "mac-1", "Lease Until": "2026-12-17T10:00:00Z"}


def test_review_moves_to_in_review_and_clears_claim() -> None:
    gh = _gh()
    assert flow_card.mark_in_review(gh, ISSUE)
    item = "ITEM_holon-agentic-coder-ref-metadata_7"
    assert gh.field_values[item]["Status"] == "In review"
    assert {field for _, field in gh.cleared} == {"Host", "Lease Until"}


def test_block_moves_to_blocked_and_comments_reason() -> None:
    gh = _gh()
    assert flow_card.mark_blocked(gh, ISSUE, "stage 4 failed")
    assert gh.field_values["ITEM_holon-agentic-coder-ref-metadata_7"]["Status"] == "Blocked"
    assert "stage 4 failed" in gh.comments[-1][1]


def test_issue_without_card_is_skipped() -> None:
    gh = FakeProjectGh()
    gh.add_issue("holon-agentic-coder-ref-metadata", 7, with_card=False)
    assert not flow_card.claim_card(gh, ISSUE, "mac-1", "2026-12-17T10:00:00Z")
    assert not gh.field_values


def test_main_reports_skipped_when_no_card(capsys: pytest.CaptureFixture[str]) -> None:
    gh = FakeProjectGh()
    gh.add_issue("holon-agentic-coder-ref-metadata", 7, with_card=False)
    assert flow_card.main(["review", ISSUE], gh=gh) == 1
    assert "skipped" in capsys.readouterr().out


def test_set_text_field_rejects_unknown_field() -> None:
    gh = _gh()
    with pytest.raises(RuntimeError, match="not found"):
        project_cards.set_text_field(gh, "ITEM_x", "Nope", "v")
