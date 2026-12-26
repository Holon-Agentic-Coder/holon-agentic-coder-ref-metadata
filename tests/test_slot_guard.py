import json
import os
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
import slot_guard
import timestamps

CARD = slot_guard.Card("title", "")
REF = "holon-agentic-coder#1"


RUNNING = slot_guard.Run("demo", REF, True, True, timedelta(hours=1), "", 1.0)


def texts(found: list[slot_guard.Finding]) -> list[str]:
    return [finding.text for finding in found]


def test_a_card_without_a_live_flow_is_reported_with_its_exit_reason() -> None:
    found = slot_guard.findings({REF: CARD}, [replace(RUNNING, live=False, reason="exit 2, refused")], 1)
    assert texts(found)[1:] == [f"{REF}: In progress, NOT RUNNING (demo): exit 2, refused"]
    assert texts(slot_guard.findings({REF: CARD}, [], 1))[1].endswith("no flow found: title")


def test_free_places_and_a_live_flow_without_an_in_progress_card_are_reported() -> None:
    assert texts(slot_guard.findings({}, [RUNNING], 3)) == [
        "free places: 1 of 3 flows are running",
        f"{REF}: running (demo), but the card is not In progress",
    ]
    assert slot_guard.findings({REF: CARD}, [RUNNING], 1) == []


def test_a_wrapper_that_never_reached_a_stage_has_not_started() -> None:
    assert "did not start" in texts(slot_guard.findings({REF: CARD}, [replace(RUNNING, started=False)], 1))[0]
    assert slot_guard.findings({REF: CARD}, [replace(RUNNING, started=False, age=timedelta(minutes=9))], 1) == []


def test_a_failed_board_read_is_an_alarm() -> None:
    found = slot_guard.findings("RuntimeError: rate limited", [RUNNING], 1)
    assert texts(found) == ["board: could not be read, so no card is checked: RuntimeError: rate limited"]
    assert "NOBODY WORKS ON IT" in slot_guard.render(found)


def test_a_card_that_names_why_it_waits_is_listed_apart() -> None:
    body = "## Blocked\n\n- **Waits for:** the review of PR 5\n"
    card = slot_guard.Card("title", slot_guard.waits_for(body))
    shown = slot_guard.render(slot_guard.findings({REF: card}, [], 0))
    assert shown.startswith("WAITS FOR A KNOWN REASON:")
    assert "waits for the review of PR 5" in shown
    assert slot_guard.waits_for("~~Waits for: a red base~~") == ""
    assert slot_guard.waits_for("It waits for nothing") == ""


def test_an_alarm_repeats_after_twenty_minutes_and_a_known_reason_does_not(tmp_path: Path) -> None:
    state = tmp_path / "state.json"
    found = [slot_guard.Finding("a", "a: idle"), slot_guard.Finding("b", "b: waits", known_reason=True)]
    assert slot_guard.fresh_findings(state, found, 0) == found
    assert slot_guard.fresh_findings(state, found, 1199) == []
    assert slot_guard.fresh_findings(state, found, 1200) == found[:1]


def write_flow(root: Path) -> None:
    (root / "todo").mkdir()
    (root / ".subagent").mkdir()
    stamp = (timestamps.utc_now() - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    (root / "todo" / "flow-demo.log").write_text(
        f"[{stamp}] ===== LAUNCH run_holon_flow.py pid=4242 wrapper todo/i.json --issue '{REF}' =====\n"
        f"[{stamp}] Refusing launch: overlap\n"
    )
    (root / ".subagent" / "flow_runs.jsonl").write_text(
        json.dumps({"pid": 4242, "exit_code": 2, "status": "failed", "halt_kind": "refused"}) + "\n"
    )


def test_a_stopped_flow_is_read_from_its_log_and_the_runs_ledger(tmp_path: Path) -> None:
    write_flow(tmp_path)
    (run,) = slot_guard.read_runs(tmp_path, set())
    assert (run.issue, run.live, run.started) == (REF, False, False)
    assert run.reason.startswith("exit 2, refused; ")
    assert run.reason.endswith("Refusing launch: overlap")
    os.utime(tmp_path / "todo" / "flow-demo.log", (0, 0))
    assert slot_guard.read_runs(tmp_path, set()) == []


def test_the_command_reports_an_unreadable_board_and_exits(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def no_board(_args: object) -> str:
        raise RuntimeError("gh is down")

    monkeypatch.setenv("HOLON_FLOW_CAP", "2")
    assert slot_guard.main(["--repo-root", str(tmp_path), "--once"], gh=no_board) == 0
    shown = capsys.readouterr().out
    assert "0 of 2 flows are running" in shown
    assert "board: could not be read" in shown
