import json
from pathlib import Path
from typing import Any

import pytest
import run_holon_flow as rhf
from resume_amendment import dropped_fields_refusal, narrowing_amendment_refusal

RECORDED: dict[str, Any] = {
    "slug": "demo",
    "goal": "g",
    "acceptance_criteria": ["one"],
    "scope": ["src/a.py", "src/b.py (new)"],
    "scope_expansion": [{"path": "src/widened.py", "reason": "r", "stage": "review"}],
    "out_of_scope": ["src/z.py"],
}


def checkpoint(plan_branch: str = "I-1-demo/P-2-ANA/_", **recorded: object) -> dict[str, Any]:
    return {
        "current_stage": "review",
        "completed_stages": ["intent", "plan", "execute"],
        "context": {
            "intent_branch": "I-1-demo/_",
            "plan_branch": plan_branch,
            "intent_data": {**RECORDED, "status": "active", **recorded},
        },
    }


def amended(**changes: object) -> dict[str, Any]:
    return {**RECORDED, "scope_expansion": [], **changes}


@pytest.mark.parametrize(
    ("changes", "named"),
    [
        ({"goal": "h", "scope": ["src/a.py"]}, "field(s) goal and also narrows the scope (scope removes src/b.py)"),
        ({"acceptance_criteria": ["two"], "out_of_scope": ["src/z.py", "src/a.py"]}, "out_of_scope adds src/a.py"),
        ({"constraints": ["c"], "reserved": ["src/b.py"]}, "reserved adds src/b.py"),
    ],
)
def test_a_replanning_change_that_narrows_the_scope_is_refused_by_name(changes: dict[str, Any], named: str) -> None:
    message = narrowing_amendment_refusal(checkpoint(), amended(**changes))
    assert message is not None
    assert named in message


@pytest.mark.parametrize(
    "changes",
    [
        {"scope": ["src/a.py"]},
        {"goal": "h"},
        {"goal": "h", "scope": ["src/a.py", "src/b.py", "src/c.py"]},
        {"goal": "h", "scope": ["src/a.py", "new: src/b.py"]},
        {"status": "draft", "scope": ["src/a.py"]},
    ],
)
def test_an_amendment_the_engine_applies_is_not_refused(changes: dict[str, Any]) -> None:
    assert narrowing_amendment_refusal(checkpoint(), amended(**changes)) is None


@pytest.mark.parametrize("same", ["src/b.py", "new: src/b.py", "./src/b.py", "/src/b.py", "src//b.py", "`src/b.py`"])
def test_another_spelling_the_engine_reads_as_the_same_path_does_not_narrow(same: str) -> None:
    assert narrowing_amendment_refusal(checkpoint(), amended(goal="h", scope=["src/a.py", same])) is None


@pytest.mark.parametrize("other", ["(new) src/b.py", "src/b.py (tests only)"])
def test_a_spelling_the_engine_reads_as_another_path_narrows(other: str) -> None:
    assert narrowing_amendment_refusal(checkpoint(), amended(goal="h", scope=["src/a.py", other])) is not None


@pytest.mark.parametrize(
    "saved",
    [
        {},
        checkpoint("I-1-demo/P-2-ANA/P-3-ANA/_"),
        checkpoint(parent_intent_id="I-0"),
        checkpoint(""),
        checkpoint("I-1-demo/P-bad/_"),
        checkpoint("I-1-demo/P-2-ANA"),
    ],
)
def test_a_flow_the_engine_does_not_amend_in_place_is_left_to_the_engine(saved: dict[str, Any]) -> None:
    assert narrowing_amendment_refusal(saved, amended(goal="h", scope=[])) is None


@pytest.mark.parametrize(("scope", "code", "waited"), [(["src/a.py"], 2, []), (["src/a.py", "src/b.py"], 2, ["ci"])])
def test_the_launcher_refuses_before_it_waits_for_the_base(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    scope: list[str],
    code: int,
    waited: list[str],
) -> None:
    steps: list[str] = []

    def base_gate(*_args: object, **_kwargs: object) -> str:
        steps.append("ci")
        return "red"

    saved = tmp_path / "checkpoint-demo.json"
    saved.write_text(json.dumps(checkpoint()))
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps(amended(goal="h", scope=scope)))
    monkeypatch.setattr(rhf, "resume_preflight_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(rhf, "base_ci_refusal", base_gate)
    result = rhf.run_flow(intent, tmp_path, "claude-agent", "claude-opus-5-5", checkpoint=saved, amend_intent=True)
    assert result == code
    assert steps == waited
    assert ("scope removes src/b.py" in capsys.readouterr().err) is (waited == [])


def test_a_recorded_field_the_intent_leaves_out_is_named_before_the_wait(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    waited: list[str] = []
    recorded = checkpoint()
    recorded["context"]["intent_data"] = {**recorded["context"]["intent_data"], "assumptions": ["a"], "constraints": []}
    saved = tmp_path / "checkpoint-demo.json"
    saved.write_text(json.dumps({**recorded, "current_stage": "review"}))
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps(amended()))
    monkeypatch.setattr(rhf, "resume_preflight_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: waited.append("ci"))
    result = rhf.run_flow(intent, tmp_path, "claude-agent", "claude-opus-5-5", checkpoint=saved, amend_intent=True)
    assert (result, waited) == (2, [])
    assert "leaves out assumptions, constraints" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("extra", "refused"),
    [
        ({"status": "open", "root_scope": ["x"], "repairs_base": True}, False),
        ({"scope_expansion": [{"path": "src/c.py", "stage": "review"}]}, False),
        ({"scope_expansion": [{"path": "src/c.py", "reason": "r"}]}, True),
    ],
)
def test_only_fields_the_engine_keeps_by_itself_may_be_left_out(extra: dict[str, Any], refused: bool) -> None:
    saved = checkpoint()
    saved["context"]["intent_data"] = {**saved["context"]["intent_data"], **extra}
    given = {key: value for key, value in amended().items() if key != "scope_expansion"}
    assert (dropped_fields_refusal(saved, given) is not None) is refused


def test_a_checkpoint_without_an_intent_has_no_field_to_leave_out() -> None:
    assert dropped_fields_refusal({}, amended()) is None
