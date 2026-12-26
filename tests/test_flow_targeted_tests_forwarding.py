import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
import run_holon_flow
import slot_keeper_holds
from flow_resume_hint import stop_hint_lines
from flow_targeted_tests import NO_FULL_SUITE_CONSTRAINT, full_suite_constraint_refusal
from slot_keeper_queue import Entry, Environment
from test_flow_amend_intent_forwarding import stub_launch

EXECUTE = "--targeted-execute-tests"
REVIEW = "--targeted-review-tests"


def write_checkpoint(path: Path, **context: object) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"context": context}))
    return path


def launch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **options: Any) -> list[str]:
    code, cmds = run(tmp_path, monkeypatch, [NO_FULL_SUITE_CONSTRAINT], **options)
    assert code == 0
    return cmds[0]


def passed(cmd: list[str]) -> list[str]:
    return [flag for flag in cmd if flag in (EXECUTE, REVIEW)]


def run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, constraints: object, **options: Any
) -> tuple[int, list[list[str]]]:
    intent_path, cmds, _ = stub_launch(tmp_path, monkeypatch)
    intent_path.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["a.py"], "constraints": constraints}))
    return run_holon_flow.run_flow(intent_path, tmp_path, "claude-agent", "claude-opus-5-5", **options), cmds


def test_a_launch_passes_both_flags_without_being_asked_and_logs_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert passed(launch(tmp_path, monkeypatch)) == [EXECUTE, REVIEW]
    assert f"passing {EXECUTE} {REVIEW} to holon flow" in "".join(capsys.readouterr())


@pytest.mark.parametrize("context", [{}, {"targeted_execute_tests": False, "targeted_review_tests": False}])
def test_a_resume_from_any_checkpoint_passes_both_flags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, context: dict[str, bool]
) -> None:
    checkpoint = write_checkpoint(tmp_path / "chk.json", **context)
    assert passed(launch(tmp_path, monkeypatch, checkpoint=checkpoint)) == [EXECUTE, REVIEW]


def test_a_resume_without_a_checkpoint_passes_both_flags(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert passed(launch(tmp_path, monkeypatch, from_stage="review")) == [EXECUTE, REVIEW]


@pytest.mark.parametrize("constraints", [None, [], ["run the tests"], NO_FULL_SUITE_CONSTRAINT[:-1]])
def test_a_new_intent_without_the_constraint_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], constraints: object
) -> None:
    code, cmds = run(tmp_path, monkeypatch, constraints)
    assert (code, cmds) == (2, [])
    assert NO_FULL_SUITE_CONSTRAINT in "".join(capsys.readouterr())


def test_a_resume_of_an_intent_without_the_constraint_only_warns(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    code, cmds = run(tmp_path, monkeypatch, [], checkpoint=write_checkpoint(tmp_path / "chk.json"))
    assert (code, len(cmds)) == (0, 1)
    assert "Resuming an intent without the test constraint" in "".join(capsys.readouterr())


def test_the_constraint_is_found_as_text_or_as_one_item_however_it_is_wrapped() -> None:
    wrapped = NO_FULL_SUITE_CONSTRAINT.replace(", ", ",\n  ")
    assert full_suite_constraint_refusal({"constraints": wrapped}) is None
    assert full_suite_constraint_refusal({"constraints": ["other", NO_FULL_SUITE_CONSTRAINT]}) is None


def keeper_entry(tmp_path: Path, kind: str, constraints: list[str]) -> Entry:
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "scope": ["a.py"], "constraints": constraints}))
    write_checkpoint(tmp_path / "chk.json")
    checkpoint = "chk.json" if kind == "resume" else None
    return Entry(kind=kind, issue="r#1", intent_path=str(intent), target_worktree=str(tmp_path), checkpoint=checkpoint)


@pytest.mark.parametrize("kind", ["new", "resume"])
def test_the_slot_keeper_passes_both_flags(tmp_path: Path, kind: str) -> None:
    environment = Environment(
        root=tmp_path,
        process_lines=list,
        open_pr_files=dict,
        launch=lambda argv, cwd, log: None,
        now=datetime.now,
        model="opus",
    )
    argv = slot_keeper_holds.flow_argv(environment, keeper_entry(tmp_path, kind, []))
    assert passed(argv) == [EXECUTE, REVIEW]


def test_the_slot_keeper_holds_a_new_entry_and_warns_on_a_resume_without_the_constraint(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    failure = slot_keeper_holds.intent_failure
    assert failure(tmp_path, keeper_entry(tmp_path, "new", [])) == "check:no-full-suite-constraint-missing"
    assert failure(tmp_path, keeper_entry(tmp_path, "new", [NO_FULL_SUITE_CONSTRAINT])) is None
    assert failure(tmp_path, keeper_entry(tmp_path, "resume", [])) is None
    assert "without the test constraint" in capsys.readouterr().err


def test_the_command_line_flags_are_still_accepted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_holon_flow, "run_flow", lambda **kwargs: 2)
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g"}))
    monkeypatch.setattr(sys, "argv", ["run_holon_flow.py", str(intent), EXECUTE, REVIEW, "--dry-run"])
    with pytest.raises(SystemExit) as stopped:
        run_holon_flow.main()
    assert stopped.value.code == 2


def test_the_manual_resume_hint_always_carries_both_flags() -> None:
    _, command = stop_hint_lines({}, "i.json", "/w", "claude-agent", "opus", "/w/chk.json", True)
    assert command.rstrip().endswith(f"--checkpoint /w/chk.json {EXECUTE} {REVIEW}")
