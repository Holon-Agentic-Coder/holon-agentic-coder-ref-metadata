import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import launch_readiness  # noqa: E402
from launch_readiness_compatibility import compatibility_refusal, introductions  # noqa: E402

SIDE_BY_SIDE = (
    "ty runs side by side with mypy; both stay backward compatible for open PRs and running flows, and mypy retires "
    "in a later slice once ty is clean and blocking."
)


def intent(goal: str, **fields: object) -> dict[str, object]:
    return {"slug": "compat", "goal": goal, "scope": ["src/a.py"], "assumptions": [], "constraints": [], **fields}


@pytest.mark.parametrize(
    "goal",
    [
        "Add a new type checker, ty, to the lint task.",
        "Introduce a pinned dependency on ty.",
        "Add a through-import check to the test suite.",
        "Write the new fields.",
        "Add an int field to the ledger row.",
    ],
)
def test_an_intent_introducing_something_new_without_a_compatibility_plan_is_refused(goal: str) -> None:
    refusal = compatibility_refusal(intent(goal))
    assert refusal is not None
    assert "Refused (compatibility)" in refusal
    assert "compatibility plan" in refusal and "retirement condition" in refusal


@pytest.mark.parametrize("field", ["assumptions", "constraints"])
def test_a_compatibility_plan_with_a_retirement_condition_passes(field: str) -> None:
    assert compatibility_refusal(intent("Add a new type checker, ty.", **{field: [SIDE_BY_SIDE]})) is None


def test_a_plan_without_a_retirement_condition_is_refused_naming_only_that() -> None:
    refusal = compatibility_refusal(intent("Add a new gate.", assumptions=["Both checks run side by side."]))
    assert refusal is not None
    assert "retirement condition" in refusal and "compatibility plan" not in refusal


def test_a_new_check_script_workflow_or_hook_in_scope_needs_a_plan() -> None:
    new_gates = (
        ".github/workflows/typecheck.yml (new)",
        "scripts/check_ty_pins.py (new)",
        ".githooks/hooks/pre-push (new)",
    )
    for path in new_gates:
        found = introductions(intent("Tidy the module.", scope=[path]))
        assert found == [f"new file: {path.removesuffix(' (new)')}"]


@pytest.mark.parametrize(
    "goal",
    [
        "Inline the shallow wrappers; no new dependency and no behaviour change.",
        "Add type annotations so the mypy check passes.",
        "New scripts/markdown_table.py holds the shared function.",
        "Keep every existing check green without new tools.",
    ],
)
def test_goals_that_introduce_nothing_new_need_no_plan(goal: str) -> None:
    scope = ["src/a.py", "scripts/check_x.py", "tests/test_a.py (new)"]
    assert compatibility_refusal(intent(goal, scope=scope)) is None


def test_launch_readiness_refuses_an_unplanned_introduction_with_exit_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(launch_readiness, "resolve_repo", lambda repo: (None, "owner/target"))
    monkeypatch.setattr(launch_readiness, "holders", lambda *arguments: {})
    intent_file = tmp_path / "intent.json"
    intent_file.write_text(json.dumps(intent("Add a new type checker, ty.")))
    assert launch_readiness.main(["--repo", "owner/target", "--intent", str(intent_file)]) == 1
    assert "Refused (compatibility)" in capsys.readouterr().out
    intent_file.write_text(json.dumps(intent("Add a new type checker, ty.", constraints=[SIDE_BY_SIDE])))
    assert launch_readiness.main(["--repo", "owner/target", "--intent", str(intent_file)]) == 0
