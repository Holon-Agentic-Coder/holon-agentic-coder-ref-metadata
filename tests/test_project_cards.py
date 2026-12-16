from __future__ import annotations

import project_cards
import pytest
from fake_project_gh import FakeProjectGh


def test_parse_issue_ref_accepts_repo_hash_number_and_owner_qualified_forms() -> None:
    ref = project_cards.parse_issue_ref("holon-agentic-coder#880")
    assert (ref.repo, ref.number, ref.owner) == ("holon-agentic-coder", 880, "Holon-Agentic-Coder")
    assert str(ref) == "holon-agentic-coder#880"
    assert project_cards.parse_issue_ref("Other/repo#3").full_repo == "Other/repo"
    with pytest.raises(ValueError, match="repo#N"):
        project_cards.parse_issue_ref("880")


def test_acceptance_checkbox_counts_only_the_acceptance_section() -> None:
    body = (
        "## Goal\n\n- [ ] not acceptance\n\n## Acceptance criteria\n\n- [x] done\n- [ ] open\n"
        "### Detail\n\n1. [ ] nested open\n\n## Notes\n\n- [ ] ignored\n"
    )
    assert project_cards.acceptance_checkbox_counts(body) == (2, 1)
    assert project_cards.acceptance_checkbox_counts("no checklist") == (0, 0)


def test_move_card_done_sets_status_and_clears_host_and_lease() -> None:
    gh = FakeProjectGh()
    item = gh.add_issue("holon-coherence", 5)
    snapshot = project_cards.issue_snapshot(gh, project_cards.parse_issue_ref("holon-coherence#5"))
    assert snapshot is not None
    assert project_cards.move_card_done(gh, snapshot) is True
    assert gh.field_values[item] == {"Status": "Done"}
    assert gh.cleared == [(item, "Host"), (item, "Lease Until")]


def test_a_card_missing_from_the_project_is_not_moved_and_a_missing_issue_has_no_snapshot() -> None:
    gh = FakeProjectGh()
    gh.add_issue("holon-coherence", 6, with_card=False)
    snapshot = project_cards.issue_snapshot(gh, project_cards.parse_issue_ref("holon-coherence#6"))
    assert snapshot is not None
    assert project_cards.move_card_done(gh, snapshot) is False
    assert project_cards.release_card(gh, snapshot) is False
    assert project_cards.issue_snapshot(gh, project_cards.parse_issue_ref("holon-coherence#999")) is None


def test_an_unknown_status_option_is_refused() -> None:
    gh = FakeProjectGh()
    item = gh.add_issue("holon-coherence", 7)
    with pytest.raises(RuntimeError, match="no option 'Nope'"):
        project_cards.set_select_field(gh, item, "Status", "Nope")
