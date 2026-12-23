import json
import sys
from pathlib import Path
from typing import Any

import pytest
import run_holon_flow
from flow_resume_hint import stop_hint_lines
from test_flow_amend_intent_forwarding import stub_launch

EXECUTE = "--targeted-execute-tests"
REVIEW = "--targeted-review-tests"


def write_checkpoint(path: Path, **context: object) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"context": context}))
    return path


def launch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **options: Any) -> list[str]:
    intent_path, cmds, _ = stub_launch(tmp_path, monkeypatch)
    code = run_holon_flow.run_flow(intent_path, tmp_path, "claude-agent", "claude-opus-5-5", **options)
    assert code == 0
    return cmds[0]


def passed(cmd: list[str]) -> list[str]:
    return [flag for flag in cmd if flag in (EXECUTE, REVIEW)]


def test_a_launch_without_the_flags_passes_neither(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert passed(launch(tmp_path, monkeypatch)) == []


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ({"targeted_execute_tests": True}, [EXECUTE]),
        ({"targeted_review_tests": True}, [REVIEW]),
        ({"targeted_execute_tests": True, "targeted_review_tests": True}, [EXECUTE, REVIEW]),
    ],
)
def test_a_launch_passes_the_requested_flags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, options: dict[str, bool], expected: list[str]
) -> None:
    assert passed(launch(tmp_path, monkeypatch, **options)) == expected


def test_a_resume_keeps_the_mode_the_checkpoint_records(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    checkpoint = write_checkpoint(tmp_path / "chk.json", targeted_execute_tests=True, targeted_review_tests=False)
    assert passed(launch(tmp_path, monkeypatch, checkpoint=checkpoint)) == [EXECUTE]


def test_a_from_stage_resume_reads_the_default_checkpoint(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    write_checkpoint(tmp_path / ".holon" / "flow" / "checkpoint-demo.json", targeted_review_tests=True)
    assert passed(launch(tmp_path, monkeypatch, from_stage="review")) == [REVIEW]


def test_a_resume_adds_a_newly_requested_flag_to_the_recorded_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checkpoint = write_checkpoint(tmp_path / "chk.json", targeted_execute_tests=True)
    cmd = launch(tmp_path, monkeypatch, checkpoint=checkpoint, targeted_review_tests=True)
    assert passed(cmd) == [EXECUTE, REVIEW]


@pytest.mark.parametrize("content", ["not json", "[]", '{"context": {"targeted_execute_tests": "yes"}}'])
def test_a_resume_from_an_unusable_record_passes_neither(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: str
) -> None:
    checkpoint = tmp_path / "chk.json"
    checkpoint.write_text(content)
    assert passed(launch(tmp_path, monkeypatch, checkpoint=checkpoint)) == []


def test_the_command_line_flags_reach_run_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, object] = {}

    def fake_run_flow(**kwargs: object) -> int:
        seen.update(kwargs)
        return 2

    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g"}))
    monkeypatch.setattr(run_holon_flow, "run_flow", fake_run_flow)
    monkeypatch.setattr(sys, "argv", ["run_holon_flow.py", str(intent), EXECUTE, REVIEW, "--dry-run"])
    with pytest.raises(SystemExit):
        run_holon_flow.main()
    assert (seen["targeted_execute_tests"], seen["targeted_review_tests"]) == (True, True)


def test_the_manual_resume_hint_repeats_the_recorded_flags() -> None:
    checkpoint = {"context": {"targeted_execute_tests": True, "targeted_review_tests": True}}
    _, command = stop_hint_lines(checkpoint, "i.json", "/w", "claude-agent", "opus", "/w/chk.json", True)
    assert command.rstrip().endswith(f"--checkpoint /w/chk.json {EXECUTE} {REVIEW}")
