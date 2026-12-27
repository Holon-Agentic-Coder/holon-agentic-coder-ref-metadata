import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import check_failure_ledger
import flow_attempts
import flow_progress_cells
import flow_runs
import independent_check
import pytest
import run_holon_flow as rhf
import slot_guard
import slot_keeper_lifecycle
import slow_watch
import unblock_cards_and_pr_flows
import watch_limits
from test_flow_code_halt import intent_in, stub_run

GATE = "holon flow terminal gate: PR #7, ci 3/3 passed, mergeable MERGEABLE/CLEAN, calibration report in head — "
WAITS_LINE = GATE + "finished, waits for the independent check: the pull request is a draft\n"
OLD_DRAFT_LINE = GATE + "not ready: the pull request is a draft\n"
OUTAGE = "connectivity outage lasted 3600 s; gave up after 40 tries\n"
STATUS = "awaiting_independent_check"


def engine_state(worktree: Path, status: str) -> None:
    path = worktree / ".holon" / "flow" / "state-demo.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"status": status}))


def run_wrapper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, code: int, output: str
) -> tuple[int, dict[str, Any], list[Any]]:
    calls: list[Any] = []
    stub_run(monkeypatch, tmp_path, iter([(code, output)]), calls)
    outcome: dict[str, Any] = {}
    exit_code = rhf.run_flow(intent_in(tmp_path), tmp_path, "claude-agent", "claude-opus-5-5", outcome=outcome)
    return exit_code, rhf.build_flow_state("demo", exit_code, outcome, tmp_path), calls


@pytest.mark.parametrize("evidence", ["state file", "log line"])
def test_engine_exit_4_of_a_finished_flow_is_a_success_that_waits(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, evidence: str
) -> None:
    if evidence == "state file":
        engine_state(tmp_path, STATUS)
    exit_code, state, calls = run_wrapper(monkeypatch, tmp_path, 4, WAITS_LINE if evidence == "log line" else "")
    assert exit_code == 0
    assert len(calls) == 1
    assert (state["status"], state["halt_kind"]) == (STATUS, None)
    assert state["next_action"] == independent_check.NEXT_ACTION
    assert flow_runs.run_row(state, 1, False, 1)["status"] == STATUS
    assert flow_runs.run_row(state, 1, False, 1)["halt_kind"] is None


def test_engine_exit_4_that_says_nothing_about_the_check_is_a_failure_and_no_outage(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    exit_code, state, _ = run_wrapper(monkeypatch, tmp_path, 4, "boom\n")
    assert exit_code == 1
    assert state["status"] == "failed"


def test_a_real_outage_keeps_the_wrapper_code_4(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    exit_code, state, _ = run_wrapper(monkeypatch, tmp_path, 1, OUTAGE)
    assert exit_code == rhf.OUTAGE_RETRY_EXIT_CODE == 4
    assert state["status"] == "parked_outage"


@pytest.mark.parametrize(("code", "output", "status"), [(1, OLD_DRAFT_LINE, "failed"), (0, "", "completed")])
def test_the_old_engine_and_a_merged_ready_flow_are_read_as_before(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, code: int, output: str, status: str
) -> None:
    exit_code, state, _ = run_wrapper(monkeypatch, tmp_path, code, output)
    assert (exit_code, state["status"]) == (code, status)


def waiting_state(root: Path) -> Path:
    path = root / ".subagent" / "flow_demo_state.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    state = {"slug": "demo", "status": STATUS, "exit_code": 0, "pr_number": 7, "pid": 1}
    path.write_text(json.dumps(state))
    return path


def test_the_slot_keeper_leaves_the_draft_and_the_card_alone(tmp_path: Path) -> None:
    waiting_state(tmp_path)
    commands: list[list[str]] = []

    def run(argv: Sequence[str], _: Path) -> tuple[int, str, str]:
        commands.append(list(argv))
        return 0, "", ""

    environment = slot_keeper_lifecycle.Environment(
        root=tmp_path,
        process_lines=list,
        open_pr_files=dict,
        launch=lambda *_: None,
        now=lambda: datetime.now(UTC),
        run_command=run,
    )
    actions = slot_keeper_lifecycle.process_exited_flows(environment)
    assert [action.outcome for action in actions] == [STATUS]
    assert not any("ready" in command or "project" in command for command in commands)


def test_the_slot_guard_names_the_reason_for_a_waiting_card() -> None:
    run = slot_guard.Run("demo", "hac#1", False, True, slot_guard.timedelta(), f"exit 0, {STATUS}; done", 0.0)
    finding = slot_guard._card_finding("hac#1", slot_guard.Card("title", ""), run)
    assert finding is not None
    assert finding.known_reason
    assert finding.text == "hac#1: waits for the independent check (demo)"


def test_the_other_readers_call_a_waiting_flow_finished(tmp_path: Path) -> None:
    state = json.loads(waiting_state(tmp_path).read_text())
    assert slow_watch._finished(tmp_path, "demo", "")
    assert check_failure_ledger.check_halt_coverage([], [{"slug": "demo", "status": STATUS, "halt_kind": None}]) == []
    assert flow_attempts._state_halt_kind(state) is None
    assert "waits for the independent check" in unblock_cards_and_pr_flows._halt_line(state, "")
    assert independent_check.flow_waits(tmp_path, "demo")
    info = {"agent": "claude-agent", "intent": "demo.json", "worktree": str(tmp_path), "model": "m"}
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(watch_limits, "HARNESS", tmp_path)
        assert watch_limits.relaunch(info, dry_run=True).startswith("not relaunched: the flow finished")


def test_flow_progress_does_not_call_a_held_draft_ready_to_merge() -> None:
    calibrated = {"calibrate": {"status": "success"}}
    worktree: Any = SimpleNamespace(stage_results=calibrated, dirty_count=0, admission={})
    draft: Any = SimpleNamespace(is_draft=True, reviews_count=1)
    note = flow_progress_cells._derive_notes([], worktree, draft, None)
    assert note == "Finished, waits for the independent check"
