import subprocess
from pathlib import Path
from typing import Any

import pytest
import resume_retire
import run_holon_flow as rhf
from resume_retire import PlanRetireFailed, retire_plan_branches
from test_resume_preflight import (
    PLAN_BRANCH,
    _commit,
    _git,
    _planned_flow,
    _retiring_run,
    _with_origin,
    isolated_git,
)

__all__ = ["isolated_git"]

SECOND = "I-100-demo/P-300-NEW/_"


@pytest.fixture
def origin(tmp_path: Path) -> Path:
    return tmp_path / "origin.git"


@pytest.fixture
def wt(tmp_path: Path, origin: Path) -> Path:
    made = _planned_flow(tmp_path / "flow-demo")
    _git(made, "branch", SECOND, PLAN_BRANCH)
    _with_origin(made, origin)
    _git(made, "push", "-q", "origin", SECOND)
    return made


def published(wt: Path, branch: str) -> str:
    return _git(wt, "ls-remote", "origin", f"refs/heads/{branch}")


def heads(wt: Path) -> str:
    return _git(wt, "for-each-ref", "refs/heads/", "refs/remotes/origin/")


def test_a_newer_commit_on_origin_is_backed_up_too(wt: Path) -> None:
    old = _git(wt, "rev-parse", PLAN_BRANCH).strip()
    _git(wt, "checkout", "-q", PLAN_BRANCH)
    newer = _commit(wt, "plans/x.md", "n\n")
    _git(wt, "push", "-q", "origin", PLAN_BRANCH)
    _git(wt, "reset", "-q", "--hard", old)
    _git(wt, "update-ref", "refs/remotes/origin/" + PLAN_BRANCH, old)
    retire_plan_branches(wt, "demo", [PLAN_BRANCH])
    assert published(wt, PLAN_BRANCH) == ""
    assert "refs/backup/demo/P-200-OLD" in _git(wt, "for-each-ref", "--contains", newer, "refs/backup/")
    assert old in _git(wt, "for-each-ref", "refs/backup/")


def test_an_older_backup_is_never_overwritten(wt: Path) -> None:
    older = _git(wt, "rev-parse", "main").strip()
    _git(wt, "update-ref", "refs/backup/demo/P-200-OLD", older)
    tip = _git(wt, "rev-parse", PLAN_BRANCH).strip()
    retire_plan_branches(wt, "demo", [PLAN_BRANCH])
    kept = _git(wt, "for-each-ref", "--format=%(objectname)", "refs/backup/").split()
    assert set(kept) == {older, tip}


def test_no_branch_is_deleted_when_origin_refuses_one_of_two(
    wt: Path, origin: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    hook = origin / "hooks" / "update"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\ncase $1 in *P-300*) exit 1;; esac\nexit 0\n")
    hook.chmod(0o755)
    before = heads(wt)
    code, executed = _retiring_run(wt, tmp_path, monkeypatch, None, retire=(PLAN_BRANCH, SECOND))
    assert (code, executed) == (2, [])
    assert heads(wt) == before
    assert published(wt, PLAN_BRANCH) and published(wt, SECOND)


def test_no_branch_is_deleted_when_another_worktree_holds_one(wt: Path, tmp_path: Path) -> None:
    _git(wt, "worktree", "add", "-q", str(tmp_path / "other"), SECOND)
    before = heads(wt)
    with pytest.raises(PlanRetireFailed, match="another worktree"):
        retire_plan_branches(wt, "demo", [PLAN_BRANCH, SECOND])
    assert heads(wt) == before
    assert published(wt, PLAN_BRANCH)
    assert _git(wt, "for-each-ref", "refs/backup/") == ""


def test_an_unreachable_origin_deletes_nothing(wt: Path, origin: Path) -> None:
    before = heads(wt)
    origin.rename(origin.with_name("away.git"))
    with pytest.raises(PlanRetireFailed):
        retire_plan_branches(wt, "demo", [PLAN_BRANCH])
    assert heads(wt) == before


def test_a_refused_deletion_leaves_the_worktree_on_its_branch(wt: Path, origin: Path) -> None:
    _git(origin, "config", "receive.denyDeletes", "true")
    _git(wt, "checkout", "-q", PLAN_BRANCH)
    with pytest.raises(PlanRetireFailed):
        retire_plan_branches(wt, "demo", [PLAN_BRANCH])
    assert _git(wt, "symbolic-ref", "HEAD").strip() == f"refs/heads/{PLAN_BRANCH}"


def test_a_branch_without_a_tracking_ref_is_deleted_on_origin(wt: Path) -> None:
    _git(wt, "update-ref", "-d", f"refs/remotes/origin/{PLAN_BRANCH}")
    retire_plan_branches(wt, "demo", [PLAN_BRANCH])
    assert published(wt, PLAN_BRANCH) == ""


def test_a_branch_origin_already_lost_is_retired_with_its_stale_tracking_ref(wt: Path, origin: Path) -> None:
    _git(origin, "update-ref", "-d", f"refs/heads/{PLAN_BRANCH}")
    retire_plan_branches(wt, "demo", [PLAN_BRANCH])
    assert PLAN_BRANCH not in heads(wt)
    assert retire_plan_branches(wt, "demo", [PLAN_BRANCH])[0].endswith("nothing to retire")


@pytest.mark.parametrize(
    "step", ["claim_flow", "run_prerequisites_check", "launch_refusal", "plan_branch_pick_refusal"]
)
def test_a_start_that_any_later_step_stops_keeps_the_branch(
    wt: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, step: str
) -> None:
    def claimed(*_args: object, **_kwargs: object) -> None:
        raise rhf.FlowClaimError("claimed")

    def stop(*_args: object, **_kwargs: object) -> None:
        raise SystemExit(3)

    stops = {
        "claim_flow": claimed,
        "run_prerequisites_check": stop,
        "launch_refusal": lambda *a, **k: "overlap",
        "plan_branch_pick_refusal": lambda *a, **k: (None, "pick"),
    }
    real_run_flow = rhf.run_flow

    def run_flow(*args: Any, **kwargs: Any) -> int:
        monkeypatch.setattr(rhf, step, stops[step])
        return real_run_flow(*args, **kwargs)

    before = (heads(wt), published(wt, PLAN_BRANCH))
    monkeypatch.setattr(rhf, "run_flow", run_flow)
    try:
        code, executed = _retiring_run(wt, tmp_path, monkeypatch, None)
        assert (code, executed) == (2, [])
    except SystemExit as stopped:
        assert stopped.code == 3
    assert (heads(wt), published(wt, PLAN_BRANCH)) == before


def test_the_wrapper_retires_two_plans_in_one_start(wt: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    code, executed = _retiring_run(wt, tmp_path, monkeypatch, None, retire=(PLAN_BRANCH, SECOND))
    assert (code, len(executed)) == (0, 1)
    assert not published(wt, PLAN_BRANCH) and not published(wt, SECOND)
    assert subprocess.run(["git", "-C", str(wt), "fsck"], capture_output=True).returncode == 0


def test_a_branch_that_moves_on_origin_after_it_was_read_is_not_deleted(
    wt: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pushed: list[str] = []
    back_up = resume_retire._back_up

    def someone_pushes_meanwhile(repo: Path, slug: str, plan: resume_retire.RetiringPlan) -> list[str]:
        made = _git(wt, "commit-tree", "-p", plan.local, "-m", "late", f"{plan.local}^{{tree}}").strip()
        _git(wt, "push", "-q", "origin", f"{made}:refs/heads/{plan.branch}")
        pushed.append(made)
        return back_up(repo, slug, plan)

    monkeypatch.setattr(resume_retire, "_back_up", someone_pushes_meanwhile)
    with pytest.raises(PlanRetireFailed):
        retire_plan_branches(wt, "demo", [PLAN_BRANCH])
    assert published(wt, PLAN_BRANCH).split()[0] == pushed[0]
    assert _git(wt, "rev-parse", "--verify", PLAN_BRANCH)
