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
import notify_ntfy
import pytest
import run_holon_flow as rhf
import slot_guard
import slot_keeper_lifecycle
import slow_watch
import unblock_cards_and_pr_flows
import unblock_cards_and_pr_limits
import watch_limits
from test_flow_code_halt import intent_in, stub_run

GATE = "holon flow terminal gate: PR #7, ci 3/3 passed, mergeable MERGEABLE/CLEAN, calibration report in head — "
WAITS_LINE = GATE + "finished, waits for the independent check: the pull request is a draft\n"
OLD_DRAFT_LINE = GATE + "not ready: the pull request is a draft\n"
OUTAGE = "connectivity outage lasted 3600 s; gave up after 40 tries\n"
STATUS = "awaiting_independent_check"


def engine_state(worktree: Path, status: str, slug: str = "demo") -> Path:
    path = worktree / ".holon" / "flow" / f"state-{slug}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"status": status}))
    return path


def run_wrapper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, code: int, output: str, writes: str = ""
) -> tuple[int, dict[str, Any], list[Any]]:
    calls: list[Any] = []
    stub_run(monkeypatch, tmp_path, iter([(code, output)]), calls)
    engine = rhf.execute_flow_process

    def writing_engine(cmd: list[str], **kwargs: Any) -> tuple[int, str]:
        if writes:
            engine_state(tmp_path, writes)
        return engine(cmd, **kwargs)

    monkeypatch.setattr(rhf, "execute_flow_process", writing_engine)
    outcome: dict[str, Any] = {}
    exit_code = rhf.run_flow(intent_in(tmp_path), tmp_path, "claude-agent", "claude-opus-5-5", outcome=outcome)
    return exit_code, rhf.build_flow_state("demo", exit_code, outcome, tmp_path), calls


@pytest.mark.parametrize("evidence", ["state file", "log line"])
def test_engine_exit_4_of_a_finished_flow_is_a_success_that_waits(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, evidence: str
) -> None:
    output, writes = (WAITS_LINE, "") if evidence == "log line" else ("", STATUS)
    exit_code, state, calls = run_wrapper(monkeypatch, tmp_path, 4, output, writes)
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


def test_a_state_file_left_by_an_earlier_run_is_no_evidence(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    engine_state(tmp_path, STATUS)
    exit_code, state, _ = run_wrapper(monkeypatch, tmp_path, 4, "boom\n")
    assert (exit_code, state["status"]) == (1, "failed")


def test_the_engine_state_file_name_is_cleaned_like_the_engine_cleans_it(tmp_path: Path) -> None:
    engine_state(tmp_path, STATUS, "a-b-c")
    assert independent_check.engine_waits(4, "", tmp_path, "a.b/c", None)


def test_a_flag_from_an_earlier_attempt_does_not_stay(tmp_path: Path) -> None:
    outcome: dict[str, Any] = {"independent_check": True}
    assert rhf._wrapper_exit_code(1, "", tmp_path, "demo", outcome, None) == 1
    assert "independent_check" not in outcome


@pytest.mark.parametrize(("merge_state", "waits"), [("CLEAN", True), ("MERGED", False)])
def test_a_merged_pull_request_waits_for_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, merge_state: str, waits: bool
) -> None:
    calls: list[Any] = []
    stub_run(monkeypatch, tmp_path, iter([(4, WAITS_LINE)]), calls)
    verification = {"ok": True, "problems": [], "merge_state": merge_state}
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: verification)
    outcome: dict[str, Any] = {}
    assert rhf.run_flow(intent_in(tmp_path), tmp_path, "claude-agent", "claude-opus-5-5", outcome=outcome) == 0
    assert bool(outcome.get("independent_check")) is waits


@pytest.mark.parametrize(
    ("waits", "expected"), [(True, "do not merge yet"), (False, "Review and merge it when you are ready")]
)
def test_the_notice_says_whether_to_merge(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, waits: bool, expected: str
) -> None:
    sent: list[str] = []
    monkeypatch.setattr(notify_ntfy, "notify", lambda title, message, **_: sent.append(message))
    monkeypatch.setattr(rhf, "find_flow_pr", lambda *_: None)
    monkeypatch.setattr(rhf, "_calibration_done", lambda *_: True)
    intent = intent_in(tmp_path)
    rhf._notify_outcome(intent, 0, tmp_path, waits)
    assert expected in sent[0]


def test_the_unblock_report_adds_no_slowness_note_to_a_waiting_flow() -> None:
    flow: Any = SimpleNamespace(status=STATUS)
    inspector: Any = None
    assert unblock_cards_and_pr_limits._marked(inspector, flow, [], datetime.now(UTC)) is flow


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
    assert check_failure_ledger.check_halt_coverage([], [{"slug": "demo", "status": STATUS, "halt_kind": STATUS}]) == []
    assert flow_attempts._state_halt_kind(state) is None
    assert "waits for the independent check" in unblock_cards_and_pr_flows._halt_line(state, "")
    assert independent_check.flow_waits(tmp_path, "demo")
    info = {"agent": "claude-agent", "intent": "demo.json", "worktree": str(tmp_path), "model": "m"}
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(watch_limits, "HARNESS", tmp_path)
        assert watch_limits.relaunch(info, dry_run=True).startswith("not relaunched: the flow finished")


WAITING = "Finished, waits for the independent check"
BROKEN = "Not ready: CI fails or merge conflict"


@pytest.mark.parametrize(
    ("status", "mergeable", "checks", "expected"),
    [
        (STATUS, "MERGEABLE", "3/3 pass", WAITING),
        (STATUS, "MERGEABLE", "2/3 pass, 1 fail", BROKEN),
        (STATUS, "CONFLICTING", "3/3 pass", BROKEN),
        ("failed", "MERGEABLE", "3/3 pass", "Ready for maintainer merge"),
    ],
)
def test_flow_progress_says_waiting_only_for_a_recorded_and_sound_pull_request(
    tmp_path: Path, status: str, mergeable: str, checks: str, expected: str
) -> None:
    state = tmp_path / ".subagent" / "flow_demo_state.json"
    state.parent.mkdir(parents=True)
    state.write_text(json.dumps({"status": status}))
    worktree: Any = SimpleNamespace(
        stage_results={"calibrate": {"status": "success"}},
        dirty_count=2,
        admission={},
        path=tmp_path / "apps" / "hac" / "flow-demo",
        slug="demo",
    )
    draft: Any = SimpleNamespace(is_draft=True, reviews_count=1, mergeable=mergeable, ci_summary=checks)
    note = flow_progress_cells._derive_notes([], worktree, draft, None)
    assert note == f"{expected}; dirty: 2 file(s)"
