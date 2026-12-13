import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
FLOW_SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
for path in (SCRIPTS, FLOW_SCRIPTS):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import launch_readiness  # noqa: E402
import make_brief  # noqa: E402
import run_holon_flow  # noqa: E402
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
        "Add a new task typecheck-ty.",
        "Add a new workflow step.",
        "Introduce a new pin for ty.",
    ],
)
def test_an_intent_introducing_something_new_without_a_compatibility_plan_is_refused(goal: str) -> None:
    refusal = compatibility_refusal(intent(goal))
    assert refusal is not None
    assert "Refused (compatibility)" in refusal
    assert "compatibility plan" in refusal and "retirement condition" in refusal


@pytest.mark.parametrize("field", ["goal", "assumptions", "constraints"])
def test_a_compatibility_plan_with_a_retirement_condition_passes(field: str) -> None:
    if field == "goal":
        payload = intent(f"Add a new type checker, ty. Compatibility plan: {SIDE_BY_SIDE}")
    else:
        payload = intent("Add a new type checker, ty.", **{field: [SIDE_BY_SIDE]})
    assert compatibility_refusal(payload) is None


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
        "Add a measured tool call count read from tool_call_count.",
        "Append eight BenchmarkTask entries and name the eight new task ids.",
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


TY_PATCH = """diff --git a/pyproject.toml b/pyproject.toml
--- a/pyproject.toml
+++ b/pyproject.toml
@@ -10,6 +10,7 @@ dependencies = [
 dev = [
     "mypy==1.15.0",
+    "ty==1.4.0",
 ]
@@ -20,3 +21,9 @@
 [tool.taskipy.tasks]
 typecheck = "mypy"
+typecheck-ty = "ty check"
+
+[tool.ty.environment]
+python-version = "3.13"
diff --git a/.github/workflows/test-hygiene.yml b/.github/workflows/test-hygiene.yml
--- a/.github/workflows/test-hygiene.yml
+++ b/.github/workflows/test-hygiene.yml
@@ -80,3 +80,6 @@ jobs:
       - name: Type check with mypy
         run: uv run mypy
+      - name: Type check with ty
+        run: uv run ty check
"""

MACOS_HEAD_PATCH = """diff --git a/scripts/merge_queue_head.py b/scripts/merge_queue_head.py
new file mode 100644
--- /dev/null
+++ b/scripts/merge_queue_head.py
@@ -0,0 +1 @@
+def main(): return 0
diff --git a/.github/actions/macos-relevance-gate/action.yml b/.github/actions/macos-relevance-gate/action.yml
--- a/.github/actions/macos-relevance-gate/action.yml
+++ b/.github/actions/macos-relevance-gate/action.yml
@@ -10,3 +10,6 @@ runs:
     - name: macos relevance
       run: python3 -m scripts.macos_relevance
+    - name: merge queue head (decide)
+      run: python3 -m scripts.merge_queue_head
"""


def test_patch_diff_detects_pyproject_pins_tool_sections_taskipy_tasks_and_workflow_steps() -> None:
    found = introductions(intent("Run ty."), TY_PATCH)
    assert "new pin: ty==1.4.0 in pyproject.toml" in found
    assert "new config: [tool.ty] in pyproject.toml" in found
    assert "new task: typecheck-ty in pyproject.toml" in found
    assert "new step: Type check with ty in .github/workflows/test-hygiene.yml" in found


def test_replay_of_bean_0934_six_intents_fixes_false_positives_and_catches_false_negatives() -> None:
    intent_0820 = intent("Add a measured tool call count from tool_call_count.")
    intent_0748 = intent(
        "Add an optional cache_write_tokens field to TokenUsage (last, default None, so positional construction keeps "
        "working) without changing plain-text callers."
    )
    intent_0714 = intent(
        "Add ev_uncorrected, ev_bias_correction and ev_bias_rows; when they match, the report stays byte-identical "
        "and extra plan-row keys are ignored by existing checks."
    )
    intent_0831 = intent(
        "Add an int field open_tasks to PassAtOneReport; SCHEMA_VERSION stays 1 because the field is additive; "
        "name the eight new task ids.",
        constraints=["Keep SCHEMA_VERSION at 1 and keep every existing report key and its meaning."],
    )
    for ok_intent in (intent_0820, intent_0748, intent_0714, intent_0831):
        assert compatibility_refusal(ok_intent) is None

    intent_0933_unplanned = intent(
        "Run ty beside mypy.", scope=["pyproject.toml", ".github/workflows/test-hygiene.yml"]
    )
    assert compatibility_refusal(intent_0933_unplanned, TY_PATCH) is not None
    intent_0933_with_goal_plan = intent(
        "Run ty beside mypy. Compatibility plan: mypy and ty coexist and mypy retires in a later slice once clean.",
        scope=["pyproject.toml", ".github/workflows/test-hygiene.yml"],
    )
    assert compatibility_refusal(intent_0933_with_goal_plan, TY_PATCH) is None

    intent_0935_hac = intent(
        "New scripts/merge_queue_head.py and action step 'merge queue head (decide)'.",
        scope=[".github/actions/macos-relevance-gate/action.yml", "scripts/merge_queue_head.py"],
        assumptions=["Nothing is retired; push and schedule runs are unchanged."],
    )
    refusal_0935 = compatibility_refusal(intent_0935_hac, MACOS_HEAD_PATCH)
    assert refusal_0935 is not None and "compatibility plan" in refusal_0935


def test_same_slice_add_and_remove_is_refused_even_with_compatibility_statement() -> None:
    both_in_goal = intent(
        "Add ty and delete the mypy configuration.",
        assumptions=[SIDE_BY_SIDE],
    )
    refusal = compatibility_refusal(both_in_goal)
    assert refusal is not None and "same slice" in refusal

    patch_remove = (
        TY_PATCH
        + "diff --git a/pyproject.toml b/pyproject.toml\n--- a/pyproject.toml\n+++ b/pyproject.toml\n"
        + "@@ -40,3 +40,0 @@\n-[tool.mypy]\n-python_version = '3.13'\n"
    )
    assert compatibility_refusal(intent("Add ty.", assumptions=[SIDE_BY_SIDE]), patch_remove) is not None

    scope_remove = intent(
        "Replace workflow.",
        scope=[".github/workflows/new.yml (new)", ".github/workflows/old.yml (delete)"],
        assumptions=[SIDE_BY_SIDE],
    )
    assert compatibility_refusal(scope_remove) is not None


def test_run_flow_runs_preflight_compatibility_on_new_launch_and_skips_on_resume(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(run_holon_flow, "forbidden_flag_refusal", lambda flags: None)
    monkeypatch.setattr(run_holon_flow, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "launch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    launched: list[object] = []

    def fake_exec(*a: object, **_k: object) -> tuple[int, str]:
        launched.append(a)
        return 0, ""

    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_exec)

    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps(intent("Add a new type checker, ty.")))
    outcome: dict = {"step_log": run_holon_flow.StepLog()}
    code = run_holon_flow.run_flow(
        intent_path, tmp_path, "claude-agent", "claude-opus-5-5", dry_run=True, outcome=outcome
    )
    assert code == 2 and not launched
    assert "Refused (compatibility)" in capsys.readouterr().err
    assert any(step["step"] == "preflight:compatibility" for step in outcome["step_log"].steps)

    code_resume = run_holon_flow.run_flow(
        intent_path, tmp_path, "claude-agent", "claude-opus-5-5", from_stage="review", dry_run=True
    )
    assert code_resume == 0 and launched


def test_make_brief_describes_compatibility_refusal(capsys: pytest.CaptureFixture[str]) -> None:
    code = make_brief.main(["launch", "--bean", "0934", "--intent", "todo/i.json", "--model", "claude-opus-5-5"])
    assert code == 0
    assert "compatibility_refusal" in capsys.readouterr().out
