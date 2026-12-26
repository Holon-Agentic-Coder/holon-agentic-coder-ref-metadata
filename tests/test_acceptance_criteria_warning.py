import json
from pathlib import Path
from typing import Any

import launch_readiness
import launch_readiness_criteria as criteria
import pytest
import run_holon_flow
from flow_targeted_tests import NO_FULL_SUITE_CONSTRAINT
from test_flow_amend_intent_forwarding import stub_launch
from test_flow_targeted_tests_forwarding import write_checkpoint

VAGUE = "The fix is applied in every place"
WARNING = "Warning (acceptance-criteria)"


@pytest.mark.parametrize(
    "criterion",
    [
        "`holon flow --amend-intent` keeps the branch",
        "The flag --skip-cache is forwarded",
        "uv run pytest passes on the module",
        "apps/sandbox-executor/flow/cli.py forwards the value",
        "launch_readiness.py prints the line",
        "A test covers the empty selection",
        "test_resume_keeps_scope passes",
        "A closed card is refused",
        "The command exits 2 on a bad input",
    ],
)
def test_a_criterion_naming_a_command_path_test_or_failure_case_is_quiet(criterion: str) -> None:
    assert criteria.vague_criteria({"acceptance_criteria": [criterion]}) == []


@pytest.mark.parametrize("criterion", [VAGUE, "The report is clearer", "All callers use the new and/or old value"])
def test_a_criterion_naming_none_of_them_is_warned_about(criterion: str) -> None:
    lines = criteria.criteria_warnings({"acceptance_criteria": [criterion]})
    assert len(lines) == 1
    assert lines[0].startswith(WARNING)
    assert criterion in lines[0]


@pytest.mark.parametrize("intent", [{}, {"acceptance_criteria": None}, {"acceptance_criteria": "text"}])
def test_an_intent_without_a_criteria_list_is_quiet(intent: dict[str, object]) -> None:
    assert criteria.criteria_warnings(intent) == []


def test_a_resume_or_an_existing_flow_worktree_is_not_warned(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    intent = {"slug": "demo", "acceptance_criteria": [VAGUE]}
    repo_dir = tmp_path / "main"
    criteria.print_new_launch_criteria_warnings(intent, None, repo_dir)
    assert WARNING in capsys.readouterr().out
    criteria.print_new_launch_criteria_warnings(intent, "review", repo_dir)
    (tmp_path / "flow-demo").mkdir()
    criteria.print_new_launch_criteria_warnings(intent, None, repo_dir)
    assert capsys.readouterr().out == ""


def test_launch_readiness_warns_and_does_not_refuse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps({"slug": "demo", "acceptance_criteria": [VAGUE]}))
    monkeypatch.setattr(launch_readiness, "_initial_refusals", lambda _args: [])
    monkeypatch.setattr(launch_readiness, "extra_readiness_lines", lambda *_: [])
    monkeypatch.setattr(launch_readiness, "resolve_repo", lambda _repo: (None, "owner/name"))
    monkeypatch.setattr(launch_readiness, "_check_target", lambda _args, refusals, *_: len(refusals))
    assert launch_readiness.main(["--repo", "owner/name", "--intent", str(intent_path)]) == 0
    assert WARNING in capsys.readouterr().out


def run_wrapper(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **options: Any) -> int:
    intent_path, _, _ = stub_launch(tmp_path, monkeypatch)
    intent = {"slug": "demo", "goal": "g", "scope": ["a.py"], "constraints": [NO_FULL_SUITE_CONSTRAINT]}
    intent_path.write_text(json.dumps({**intent, "acceptance_criteria": [VAGUE]}))
    return run_holon_flow.run_flow(intent_path, tmp_path, "claude-agent", "claude-opus-5-5", **options)


def test_the_wrapper_warns_on_a_new_launch_and_still_launches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_wrapper(tmp_path, monkeypatch) == 0
    assert WARNING in "".join(capsys.readouterr())


def test_the_wrapper_does_not_warn_on_a_resume(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_wrapper(tmp_path, monkeypatch, checkpoint=write_checkpoint(tmp_path / "chk.json")) == 0
    assert WARNING not in "".join(capsys.readouterr())
