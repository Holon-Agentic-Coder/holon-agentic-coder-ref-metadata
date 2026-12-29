import json
from pathlib import Path
from typing import Any

import pytest
import resume_main_moves
from planned_paths import NotUnderstood, holds, touch_set_paths
from test_resume_preflight import (
    INTENT,
    PLAN_BRANCH,
    _commit,
    _git,
    _planned_flow,
    _publish_main,
    _resume,
    isolated_git,
)
from test_resume_preflight import resume_preflight as preflight

__all__ = ["isolated_git"]

APP = "## Touch Set\n- `src/app.py`\n"


@pytest.mark.parametrize(
    ("entry", "changed"),
    [
        ("- `src/planned.py`", "src/planned.py"),
        ("1. `src/planned.py`", "src/planned.py"),
        ("- Modify `src/planned.py`", "src/planned.py"),
        ("- **New** `src/planned.py`", "src/planned.py"),
        ("### Tests\n- `src/planned.py`", "src/planned.py"),
        ("  - `src/planned.py`", "src/planned.py"),
        ("- `new: src/planned.py`", "src/planned.py"),
        ("- `Makefile`", "Makefile"),
        ("- `Dockerfile`", "Dockerfile"),
        ("- `src/sub/`", "src/sub/x.py"),
        ("- `src/sub`", "src/sub/x.py"),
        ("- `src/sub/*.py`", "src/sub/x.py"),
        ("- `src/**/deep.py`", "src/deep.py"),
        ("- `src/{planned,foo}.py`", "src/planned.py"),
        ("- `src/app.py`, `src/planned.py`", "src/planned.py"),
        ("- src/planned.py: adds", "src/planned.py"),
        ("- [src/planned.py](src/planned.py)", "src/planned.py"),
        ("- `src/caf\u00e9.py`", "src/caf\u00e9.py"),
        ("- `planned.py`", "src/planned.py"),
        ("- `holon-knowledge/rules.md`", "holon-knowledge/rules.md"),
        ("- the launcher module", "src/other.py"),
        ("- `src/app.py` and its helper module", "src/other.py"),
        ("- `src/app.py`, ...", "src/other.py"),
        ("Also the launcher.", "src/other.py"),
        ("- `src/{planned, foo}.py", "src/other.py"),
    ],
)
def test_a_touch_set_entry_that_names_the_changed_file_or_is_not_understood_refuses(
    tmp_path: Path, entry: str, changed: str
) -> None:
    wt = _planned_flow(tmp_path / "flow-demo", touch_set=f"{APP}{entry}\n")
    _commit(wt, changed, "q = 9\n")
    _publish_main(wt)
    refusal, lines = _resume(wt)
    assert refusal is not None
    assert "Refused (plan-tip-ancestry)" in refusal
    assert lines == []


def test_the_line_that_is_not_understood_is_named(tmp_path: Path) -> None:
    wt = _planned_flow(tmp_path / "flow-demo", touch_set=f"{APP}- and the launcher module\n")
    _commit(wt, "src/other.py", "z = 1\n")
    _publish_main(wt)
    refusal, _ = _resume(wt)
    assert refusal is not None
    assert "plans/I-100-demo/P-200-OLD.md: - and the launcher module" in refusal


@pytest.mark.parametrize("text", ["# Plan\n", "## Touch Set\n\n## Next\n", "## Touch Set\n- none of them\n"])
def test_a_plan_without_a_readable_touch_set_is_not_understood(text: str) -> None:
    with pytest.raises(NotUnderstood):
        touch_set_paths(text)


def test_the_plain_forms_are_understood() -> None:
    text = f"{APP}- `src/b.py` (new)\n- Modify `src/c.py` (symbols: `run`, `stop`)\n\n---\n\n## Next\n- prose\n"
    assert touch_set_paths(text) == {"src/app.py", "src/b.py", "src/c.py"}


@pytest.mark.parametrize(
    "vague",
    [
        "- Everything",
        "- TBD",
        "- `TBD`",
        "- Tests",
        "- `src/app.py` and tests",
        "- `src/app.py`, tests",
        "- `src/app.py` files",
        "- tests and `src/app.py`",
        "- `src/app.py` (and helpers)",
        "- `src/app.py` (and tests)",
        "- tests, `src/app.py`",
        "- N/A",
        "- `TBD/unknown`",
    ],
)
def test_a_vague_line_refuses_the_resume_and_is_named(tmp_path: Path, vague: str) -> None:
    wt = _planned_flow(tmp_path / "flow-demo", touch_set=f"{APP}{vague}\n")
    _commit(wt, "src/other.py", "z = 1\n")
    _publish_main(wt)
    refusal, lines = _resume(wt)
    assert refusal is not None
    assert f"P-200-OLD.md: {vague}" in refusal
    assert lines == []


def test_a_root_file_without_a_dot_is_understood_when_it_exists() -> None:
    markdown = "## Touch Set\n- Makefile\n- `src/a.py` and `src/b.py` (tests)\n- Tests: `tests/a.py`\n"
    assert touch_set_paths(markdown, {"Makefile"}) == {"Makefile", "src/a.py", "src/b.py", "tests/a.py"}
    with pytest.raises(NotUnderstood):
        touch_set_paths(markdown, {"Dockerfile"})


def test_a_similar_name_is_not_held() -> None:
    assert not holds("src/app.py", "src/app.pyi")
    assert not holds("src/sub", "src/subway/x.py")
    assert not holds("src/*.py", "tests/app.py")


def test_the_touch_set_the_engine_recorded_is_used_when_the_plan_text_is_prose(tmp_path: Path) -> None:
    row = {"plan_id": "P-200-OLD", "touch_set": [{"path": "src/app.py"}, {"path": "src/planned.py", "symbols": ["a"]}]}
    for changed, refused in (("src/other.py", False), ("src/planned.py", True)):
        wt = _planned_flow(tmp_path / changed.replace("/", "-"), touch_set="## Touch Set\nThe launcher.\n")
        _git(wt, "checkout", "-q", PLAN_BRANCH)
        _commit(wt, "holon-knowledge/ledger/pending/plans/I-100-demo.jsonl", json.dumps(row) + "\n")
        _git(wt, "push", "-q", "origin", PLAN_BRANCH)
        _git(wt, "checkout", "-q", "main")
        _commit(wt, changed, "z = 1\n")
        _publish_main(wt)
        refusal = _resume(wt)[0]
        assert ("src/planned.py in" in refusal) if refusal else not refused


EXPANSION = [{"path": "src/planned.py", "reason": "r", "stage": "review"}]


@pytest.mark.parametrize(
    ("in_intent", "in_checkpoint", "in_context"),
    [
        ({"scope_expansion": EXPANSION}, {}, {}),
        ({}, {"scope_expansion": EXPANSION}, {}),
        ({"required_files": ["src/planned.py"]}, {}, {}),
        ({}, {"required_files": ["src/planned.py (new)"]}, {}),
        ({"scope": ["src/app.py", "new: src/planned.py"]}, {}, {}),
        ({"scope": ["src/app.py", {"path": "src/planned.py"}]}, {}, {}),
        ({"scope": "src/planned.py"}, {}, {}),
        ({}, {}, {"review_scope_paths": ["src/planned.py"]}),
    ],
)
def test_every_file_list_of_the_intent_and_the_checkpoint_counts(
    tmp_path: Path, in_intent: dict[str, Any], in_checkpoint: dict[str, Any], in_context: dict[str, Any]
) -> None:
    wt = _planned_flow(tmp_path / "flow-demo", touch_set=APP)
    _commit(wt, "src/planned.py", "q = 9\n")
    _publish_main(wt)
    checkpoint = tmp_path / "checkpoint.json"
    context = {"plan_branch": PLAN_BRANCH, "intent_data": {**INTENT, **in_checkpoint}, **in_context}
    checkpoint.write_text(json.dumps({"current_stage": "execute", "context": context}))
    refusal = preflight.resume_preflight_refusal(wt, "demo", {**INTENT, **in_intent}, checkpoint)
    assert refusal is not None
    assert "Refused (plan-tip-ancestry)" in refusal


def test_a_failed_fetch_refuses_instead_of_judging_an_old_main(tmp_path: Path) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    _commit(wt, "src/other.py", "z = 1\n")
    _publish_main(wt)
    (tmp_path / "flow-demo.origin.git").rename(tmp_path / "away.git")
    refusal, lines = _resume(wt)
    assert refusal is not None
    assert "origin/main could not be fetched" in refusal
    assert lines == []


def test_a_main_that_moved_only_on_origin_is_noticed(tmp_path: Path) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    known = _git(wt, "rev-parse", "main").strip()
    _commit(wt, "src/planned.py", "x = 9\n")
    _publish_main(wt)
    _git(wt, "update-ref", "refs/remotes/origin/main", known)
    refusal, _ = _resume(wt)
    assert refusal is not None
    assert "src/planned.py in" in refusal


def test_main_merged_into_the_plan_branch_after_the_plan_does_not_hide_its_changes(tmp_path: Path) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    _commit(wt, "src/planned.py", "x = 9\n")
    _publish_main(wt)
    _git(wt, "merge", "-q", "--no-edit", "main")
    _git(wt, "push", "-q", "origin", PLAN_BRANCH)
    _git(wt, "checkout", "-q", "main")
    _commit(wt, "src/other.py", "z = 1\n")
    _publish_main(wt)
    refusal, _ = _resume(wt)
    assert refusal is not None
    assert "src/planned.py in" in refusal


def test_every_checked_commit_is_named_in_the_log_and_the_report(tmp_path: Path) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    shas = [_commit(wt, f"src/o{number}.py", "s\n")[:7] for number in range(13)]
    _publish_main(wt)
    refusal, lines = _resume(wt, state_dir=tmp_path / "state")
    assert refusal is None
    report = (tmp_path / "state" / "flow_demo_resume_preflight.json").read_text()
    assert all(sha in lines[0] and sha in report for sha in shas)


def test_a_change_made_only_in_a_merge_commit_is_seen(tmp_path: Path) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    _git(wt, "checkout", "-q", "-b", "side")
    _commit(wt, "src/other.py", "s\n")
    _git(wt, "checkout", "-q", "main")
    _commit(wt, "src/m.py", "m\n")
    _git(wt, "merge", "-q", "--no-ff", "--no-commit", "side")
    (wt / "src/planned.py").write_text("changed in the merge\n")
    _git(wt, "add", "src/planned.py")
    _git(wt, "commit", "-q", "-m", "merge")
    _publish_main(wt)
    refusal, _ = _resume(wt)
    assert refusal is not None
    assert "src/planned.py in" in refusal


def test_commits_git_cannot_list_are_no_approval(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    _commit(wt, "src/other.py", "s\n")
    _publish_main(wt)
    monkeypatch.setattr(resume_main_moves, "git_stdout", lambda *_arguments: None)
    refusal, lines = _resume(wt)
    assert refusal is not None
    assert "git could not list the commits since" in refusal
    assert lines == []


@pytest.mark.parametrize("changed", ["src/other.py", "src/planned.py"])
def test_a_main_merged_completely_after_the_plan_is_still_checked(tmp_path: Path, changed: str) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    _commit(wt, changed, "x = 9\n")
    _publish_main(wt)
    _git(wt, "checkout", "-q", PLAN_BRANCH)
    _git(wt, "merge", "-q", "--no-edit", "main")
    _git(wt, "push", "-q", "origin", PLAN_BRANCH)
    refusal, lines = _resume(wt)
    if changed == "src/planned.py":
        assert refusal is not None
        assert "src/planned.py in" in refusal
        assert lines == []
    else:
        assert refusal is None
        assert len(lines) == 1
        assert "add src/other.py" in lines[0]


def test_a_plan_written_on_the_newest_main_needs_no_check(tmp_path: Path) -> None:
    assert _resume(_planned_flow(tmp_path / "flow-demo")) == (None, [])
