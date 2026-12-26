import json
from pathlib import Path

import flow_outage
import pytest
import run_holon_flow as rhf
from resume_catch_up import catch_up_refusal
from test_resume_preflight import INTENT, PLAN_BRANCH, _commit, _git, _planned_flow, _with_origin, isolated_git

__all__ = ["isolated_git"]

FLOW_BRANCH = "I-100-demo/P-200-OLD/E-300-RUN/_"


@pytest.fixture
def wt(tmp_path: Path) -> Path:
    made = _planned_flow(tmp_path / "flow-demo")
    _with_origin(made, tmp_path / "origin.git")
    _git(made, "checkout", "-q", "-b", FLOW_BRANCH)
    _commit(made, "src/app.py", "x = 2\n")
    _git(made, "push", "-q", "origin", FLOW_BRANCH)
    return made


def saved_checkpoint(wt: Path, stage: str = "review") -> Path:
    path = wt / ".holon" / "flow" / "checkpoint-demo.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    context = {"plan_branch": PLAN_BRANCH, "execution_branch": FLOW_BRANCH, "intent_data": INTENT}
    path.write_text(json.dumps({"current_stage": stage, "completed_stages": ["intent", "plan"], "context": context}))
    return path


def head(wt: Path, ref: str = "HEAD") -> str:
    return _git(wt, "rev-parse", ref).strip()


def push_by_hand(wt: Path, rel: str = "tests/fix.py", branch: str = FLOW_BRANCH) -> str:
    other = wt.parent / "by-hand"
    _git(wt, "worktree", "add", "-q", "--detach", str(other), f"refs/heads/{branch}")
    pushed = _commit(other, rel, "fixed = 1\n")
    _git(other, "push", "-q", "origin", f"HEAD:refs/heads/{branch}")
    _git(wt, "worktree", "remove", "--force", str(other))
    _git(wt, "update-ref", f"refs/remotes/origin/{branch}", head(wt, branch))
    return pushed


def resume(
    wt: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, base_gate: object = None
) -> tuple[int, list[str]]:
    started: list[str] = []

    def engine(*_arguments: object, **_kwargs: object) -> tuple[int, str]:
        started.append(head(wt))
        return 0, ""

    monkeypatch.setattr(rhf, "STATE_DIR", tmp_path / ".subagent")
    monkeypatch.setattr(rhf, "base_ci_refusal", base_gate or (lambda *a, **k: None))
    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda _w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda _agent: {})
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(rhf, "execute_flow_process", engine)
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps(INTENT))
    code = rhf.run_flow(intent, wt, "claude-agent", "claude-opus-5-5", checkpoint=saved_checkpoint(wt))
    return code, started


def test_a_worktree_behind_its_remote_branch_resumes_at_the_remote_head(
    wt: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pushed = push_by_hand(wt)
    assert head(wt) != pushed
    assert resume(wt, tmp_path, monkeypatch) == (0, [pushed])
    assert (wt / "tests/fix.py").is_file()


def test_a_fix_pushed_during_the_base_wait_is_taken_in_too(
    wt: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pushed: list[str] = []

    def waited(*_arguments: object, **_kwargs: object) -> None:
        pushed.append(push_by_hand(wt))

    assert resume(wt, tmp_path, monkeypatch, base_gate=waited) == (0, pushed)
    assert len(pushed) == 1


def test_a_branch_that_moved_on_both_sides_is_refused_with_both_heads(
    wt: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    pushed = push_by_hand(wt)
    own = _commit(wt, "src/own.py", "y = 1\n")
    assert resume(wt, tmp_path, monkeypatch) == (2, [])
    shown = capsys.readouterr()
    assert "has moved on both sides" in shown.out + shown.err
    assert own in shown.out + shown.err
    assert pushed in shown.out + shown.err
    assert head(wt) == own


@pytest.mark.parametrize("staged", [False, True])
def test_a_behind_worktree_with_uncommitted_changes_is_refused_and_left_unchanged(wt: Path, staged: bool) -> None:
    push_by_hand(wt)
    before = head(wt)
    (wt / "src/app.py").write_text("x = 99\n")
    if staged:
        _git(wt, "add", "src/app.py")
    refusal = catch_up_refusal(wt, "demo", saved_checkpoint(wt), None)
    assert refusal is not None
    assert "uncommitted changes (src/app.py)" in refusal
    assert head(wt) == before
    assert (wt / "src/app.py").read_text() == "x = 99\n"


def test_an_untracked_file_stays_and_only_blocks_when_it_would_be_overwritten(wt: Path) -> None:
    pushed = push_by_hand(wt)
    before = head(wt)
    (wt / "tests").mkdir(exist_ok=True)
    (wt / "tests/fix.py").write_text("mine\n")
    refusal = catch_up_refusal(wt, "demo", saved_checkpoint(wt), None)
    assert refusal is not None
    assert "tests/fix.py" in refusal
    assert head(wt) == before
    (wt / "tests/fix.py").rename(wt / "tests/note.py")
    assert catch_up_refusal(wt, "demo", saved_checkpoint(wt), None) is None
    assert head(wt) == pushed
    assert (wt / "tests/note.py").read_text() == "mine\n"


@pytest.mark.parametrize("ahead", [False, True])
def test_a_level_or_ahead_worktree_is_resumed_as_it_is(
    wt: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ahead: bool
) -> None:
    if ahead:
        _commit(wt, "src/own.py", "y = 1\n")
        (wt / "src/own.py").write_text("y = 2\n")
    before = head(wt)
    assert resume(wt, tmp_path, monkeypatch) == (0, [before])


def test_a_flow_branch_that_is_not_checked_out_is_brought_forward_too(wt: Path) -> None:
    pushed = push_by_hand(wt)
    _git(wt, "checkout", "-q", PLAN_BRANCH)
    plan_head = head(wt)
    assert catch_up_refusal(wt, "demo", saved_checkpoint(wt), None) is None
    assert (head(wt), head(wt, FLOW_BRANCH)) == (plan_head, pushed)


def test_a_restart_from_the_plan_looks_at_the_plan_branch_only(wt: Path) -> None:
    push_by_hand(wt)
    _commit(wt, "src/own.py", "y = 1\n")
    assert catch_up_refusal(wt, "demo", saved_checkpoint(wt), "plan") is None
    assert catch_up_refusal(wt, "demo", saved_checkpoint(wt), "review") is not None


def test_an_origin_that_cannot_be_read_refuses(wt: Path, tmp_path: Path) -> None:
    (tmp_path / "origin.git").rename(tmp_path / "away.git")
    refusal = catch_up_refusal(wt, "demo", saved_checkpoint(wt), None)
    assert refusal is not None
    assert "could not read" in refusal


def test_an_outage_while_reading_the_branch_is_retried(
    wt: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    answers = iter(["Refused: could not read it (Could not resolve host: github.com)", None, None])
    monkeypatch.setattr(rhf, "catch_up_refusal", lambda *a, **k: next(answers))
    monkeypatch.setattr(flow_outage, "PREFLIGHT_NETWORK_RETRY_DELAYS", (0.0,))
    assert resume(wt, tmp_path, monkeypatch)[0] == 0
