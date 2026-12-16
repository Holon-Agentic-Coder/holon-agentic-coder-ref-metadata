import json
from collections.abc import Sequence
from typing import Any

import prioritise_issues
import prioritise_issues_apply as apply
import prioritise_issues_data as data
import prioritise_issues_document as document
import prioritise_issues_rank as rank
import prioritise_issues_scan as scan
import pytest
from fake_project_gh import FakeProjectGh


def raw_issue(repo: str, number: int, labels: Sequence[str] = (), body: str = "", title: str = "t") -> dict[str, Any]:
    return {"repo": repo, "number": number, "title": title, "body": body, "labels": [{"name": n} for n in labels]}


def issue(number: int, repo: str = "holon-agentic-coder", **kwargs: Any) -> scan.TriageIssue:
    card = kwargs.pop("card", {"item_id": f"ITEM{number}", "status": "Ready", "priority": "P1", "board_index": "0"})
    return scan.build_issue(raw_issue(repo, number, **kwargs), card)


class TestPriorityAndExclusion:
    def test_priority_label_beats_card_and_default(self) -> None:
        assert issue(9001, labels=["priority:P2"]).priority == "P2"
        assert issue(9002, card={"status": "Ready", "priority": "P0"}).priority == "P0"
        assert scan.build_issue(raw_issue("holon-coherence", 9003), None).priority == "P1"

    def test_card_missing_reads_as_no_card(self) -> None:
        assert scan.build_issue(raw_issue("holon-coherence", 9003), None).status == "No card"

    def test_done_cards_are_excluded_but_counted(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(
            scan, "fetch_open_issues", lambda gh: [raw_issue("holon-coherence", 1), raw_issue("holon-coherence", 2)]
        )
        cards = {"holon-coherence#1": {"item_id": "A", "status": "Done", "priority": "P1", "board_index": "0"}}
        monkeypatch.setattr(scan, "fetch_cards", lambda gh: cards)
        active, stats = scan.scan_issues(lambda args: "")
        assert [i.ref for i in active] == ["holon-coherence#2"]
        assert stats == {"open": 2, "active": 1, "done_but_open": 1}

    def test_fetch_cards_reads_repository_number_status_and_priority(self) -> None:
        payload = {
            "items": [
                {
                    "id": "PVTI_1",
                    "status": "Ready",
                    "priority": "P0",
                    "content": {"number": 7, "repository": "Holon-Agentic-Coder/holon-coherence"},
                },
                {"id": "PVTI_2", "content": {"type": "DraftIssue"}},
            ]
        }
        cards = scan.fetch_cards(lambda args: json.dumps(payload))
        assert cards == {
            "holon-coherence#7": {"item_id": "PVTI_1", "status": "Ready", "priority": "P0", "board_index": "0"}
        }


class TestRanking:
    def test_unmet_acceptance_sorts_first_then_priority_then_number_desc(self) -> None:
        low = issue(9001, labels=["priority:P2"])
        newer = issue(9003, labels=["priority:P1"])
        older = issue(9002, labels=["priority:P1"])
        unmet = issue(9000, labels=["priority:P2", "unmet-acceptance"])
        ordered = rank.rank_issues([low, newer, older, unmet])
        assert [i.number for i in ordered] == [9000, 9003, 9002, 9001]

    def test_overrides_precede_plain_and_out_of_audit_is_p3_last(self) -> None:
        override_ref = next(iter(data.OVERRIDES))
        out_ref = next(iter(data.OUT_OF_AUDIT_SCOPE))
        repo, _, number = override_ref.partition("#")
        out_repo, _, out_number = out_ref.partition("#")
        override = issue(int(number), repo)
        out_of_audit = issue(int(out_number), out_repo, labels=["priority:P0"])
        plain = issue(9999, labels=["priority:P2"])
        ordered = rank.rank_issues([out_of_audit, plain, override])
        assert [i.ref for i in ordered] == [override_ref, plain.ref, out_ref]
        assert ordered[-1].priority == "P3"

    def test_blocked_issue_follows_its_open_blocker(self) -> None:
        blocker = issue(9001, labels=["priority:P2"])
        blocked = issue(9002, labels=["priority:P0"], body="Blocked by: holon-agentic-coder#9001")
        ordered = rank.rank_issues([blocked, blocker])
        assert [i.number for i in ordered] == [9001, 9002]

    def test_blocker_cycle_does_not_loop(self) -> None:
        first = issue(9001, body="blocked by holon-agentic-coder#9002")
        second = issue(9002, body="blocked by holon-agentic-coder#9001")
        assert len(rank.rank_issues([first, second])) == 2

    def test_shared_file_forms_one_lane_and_loners_have_none(self) -> None:
        first = issue(9001, body="touches `src/a/flow.py`")
        second = issue(9002, body="also `src/a/flow.py` and `src/b/x.py`")
        third = issue(9003, body="touches `src/b/x.py`")
        loner = issue(9004, body="touches `src/z/only.py`")
        rank.rank_issues([first, second, third, loner])
        assert first.lane == second.lane == third.lane != ""
        assert loner.lane == ""


class TestDocument:
    def test_matrix_uses_standard_columns_and_repo_refs(self) -> None:
        ordered = rank.rank_issues([issue(9001, labels=["unmet-acceptance"], title="a | b")])
        stats = {"open": 3, "active": 1, "done_but_open": 2}
        text = document.generate_triage_document(ordered, stats, "TS")
        assert "| Priority | Status | Impact | Sizing | Issue | Title | Domain | Dependencies / Notes |" in text
        assert "holon-agentic-coder#9001" in text
        assert "a \\| b" in text
        assert "unmet-acceptance first" in text
        assert "**Excluded (card in Done)**: 2" in text


class TestApply:
    def test_priority_plan_lists_only_differences(self) -> None:
        changed = issue(9001, labels=["priority:P0"])
        same = issue(9002, labels=["priority:P1"])
        plan = apply.plan_priority_changes([changed, same])
        assert [c.issue.number for c in plan] == [9001]

    def test_order_plan_skips_columns_already_in_order(self) -> None:
        first = issue(9001, card={"item_id": "A", "status": "Ready", "priority": "P1", "board_index": "0"})
        second = issue(9002, card={"item_id": "B", "status": "Ready", "priority": "P1", "board_index": "1"})
        assert apply.plan_order_moves([first, second]) == []
        moves = apply.plan_order_moves([second, first])
        assert [(m.issue.number, m.after.number if m.after else None) for m in moves] == [(9002, None), (9001, 9002)]

    def test_apply_plan_sets_priority_and_positions(self) -> None:
        gh = FakeProjectGh()
        calls: list[list[str]] = []
        first = issue(9001, labels=["priority:P0"])
        second = issue(9002, card={"item_id": "B", "status": "Ready", "priority": "P1", "board_index": "0"})
        second.board_index = 5
        moves = apply.plan_order_moves([second, first])

        def recording_gh(args: Sequence[str]) -> str:
            calls.append(list(args))
            if "updateProjectV2ItemPosition" in " ".join(args):
                return json.dumps({"data": {}})
            return gh(args)

        apply.apply_plan(recording_gh, apply.plan_priority_changes([first]), moves)
        mutations = [" ".join(c) for c in calls if "updateProjectV2ItemPosition" in " ".join(c)]
        assert len(mutations) == 2
        assert "after=ITEM9001" not in mutations[0]
        assert "after=B" in mutations[1]

    def test_close_requires_evidence_and_ticked_acceptance(self) -> None:
        gh = FakeProjectGh()
        gh.add_issue("holon-agentic-coder", 5, body="## Acceptance\n\n- [ ] one\n- [x] two\n")
        gh.add_issue("holon-agentic-coder", 6, body="## Acceptance\n\n- [x] one\n")
        with pytest.raises(ValueError, match="evidence"):
            apply.close_solved_issue(gh, "holon-agentic-coder#6", "  ", True)
        with pytest.raises(ValueError, match="unticked"):
            apply.close_solved_issue(gh, "holon-agentic-coder#5", "PR 1", True)
        assert gh.closed == []
        assert (
            apply.close_solved_issue(gh, "holon-agentic-coder#6", "PR 1", False) == "would close holon-agentic-coder#6"
        )
        assert gh.closed == []
        assert apply.close_solved_issue(gh, "holon-agentic-coder#6", "PR 1", True) == "closed holon-agentic-coder#6"
        assert gh.closed == [6]


class TestCarriedOverTables:
    def test_override_tables_are_keyed_by_issue_ref_and_free_of_the_old_tracker(self) -> None:
        refs = [*data.OVERRIDES, *data.OUT_OF_AUDIT_SCOPE]
        assert refs and all(scan.REF_RE.fullmatch(ref) for ref in refs)
        assert {v["priority"] for v in data.OUT_OF_AUDIT_SCOPE.values()} == {"P3"}


def test_main_dry_run_prints_matrix_and_plan(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(scan, "fetch_open_issues", lambda gh: [raw_issue("holon-coherence", 3, ["priority:P0"])])
    cards = {"holon-coherence#3": {"item_id": "A", "status": "Ready", "priority": "P2", "board_index": "0"}}
    monkeypatch.setattr(scan, "fetch_cards", lambda gh: cards)
    assert prioritise_issues.main(["--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "holon-coherence#3" in out
    assert "priority holon-coherence#3: P2 -> P0" in out


def test_main_close_reports_refusal(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    gh = FakeProjectGh()
    gh.add_issue("holon-coherence", 4, body="## Acceptance\n\n- [ ] open\n")
    monkeypatch.setattr(prioritise_issues.project_cards, "run_gh", gh)
    assert prioritise_issues.main(["--close", "holon-coherence#4", "--evidence", "x"]) == 1
    assert "unticked" in capsys.readouterr().err
