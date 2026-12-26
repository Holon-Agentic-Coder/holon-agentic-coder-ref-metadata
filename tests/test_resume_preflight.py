import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
import resume_preflight
import run_holon_flow as rhf


@pytest.fixture(autouse=True)
def isolated_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for key, value in {
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }.items():
        monkeypatch.setenv(key, value)


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def _commit(repo: Path, rel: str, text: str) -> str:
    target = repo / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    _git(repo, "add", rel)
    _git(repo, "commit", "-q", "-m", f"add {rel}")
    return _git(repo, "rev-parse", "HEAD").strip()


def _make_repo(path: Path) -> Path:
    path.mkdir(parents=True)
    _git(path, "init", "-q", "-b", "main")
    _commit(path, "src/app.py", "x = 1\n")
    origin = path.parent / f"{path.name}.origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    _git(path, "remote", "add", "origin", str(origin))
    _publish(path)
    return path


def _publish(repo: Path) -> None:
    _git(repo, "push", "-q", "origin", "main")


def _write_checkpoint(wt: Path, slug: str, plan_branch: str, current_stage: str = "execute") -> Path:
    chk = wt / ".holon" / "flow" / f"checkpoint-{slug}.json"
    chk.parent.mkdir(parents=True, exist_ok=True)
    chk.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "intent_slug": slug,
                "current_stage": current_stage,
                "completed_stages": ["intent", "plan"],
                "context": {
                    "plan_branch": plan_branch,
                    "intent_data": {"slug": slug, "goal": "g", "scope": ["src/app.py"]},
                },
            }
        ),
        encoding="utf-8",
    )
    return chk


def test_plan_tip_predating_origin_main_refuses_stage_three_resume_and_allows_review(tmp_path: Path) -> None:
    wt = _make_repo(tmp_path / "flow-demo")
    plan_branch = "I-100-demo/P-200-OLD/_"
    _git(wt, "checkout", "-q", "-b", plan_branch)
    _commit(wt, "plans/I-100-demo/P-200-OLD.md", "## Touch Set\n- `src/app.py`\n")
    _git(wt, "push", "-q", "origin", "HEAD")

    _git(wt, "checkout", "-q", "main")
    _commit(wt, "src/app.py", "x = 2\n")
    _publish(wt)
    _git(wt, "checkout", "-q", plan_branch)

    chk = _write_checkpoint(wt, "demo", plan_branch, current_stage="execute")
    state_dir = tmp_path / ".subagent"
    intent = {"slug": "demo", "goal": "g", "scope": ["src/app.py"]}

    refusal = resume_preflight.resume_preflight_refusal(wt, "demo", intent, chk, from_stage=None, state_dir=state_dir)
    assert refusal is not None
    assert "Refused (plan-tip-ancestry)" in refusal
    assert "never re-cut" in refusal
    report = json.loads((state_dir / "flow_demo_resume_preflight.json").read_text())
    assert report["ok"] is False

    assert resume_preflight.resume_preflight_refusal(wt, "demo", intent, chk, from_stage="review") is None
    assert (
        resume_preflight.resume_preflight_refusal(
            wt, "demo", intent, chk, from_stage=None, accept_failures=("plan-tip-ancestry",)
        )
        is None
    )


def test_out_of_scope_ruff_and_prettier_failures_are_refused_and_in_scope_allowed(tmp_path: Path) -> None:
    wt = _make_repo(tmp_path / "flow-demo")
    _commit(wt, ".github/workflows/test-hygiene.yml", "steps:\n  - run: npx --yes prettier@3.10.2 --check '**/*.md'\n")
    _publish(wt)

    plan_branch = "I-100-demo/P-200-NEW/_"
    _git(wt, "checkout", "-q", "-b", plan_branch)
    _commit(wt, "plans/I-100-demo/P-200-NEW.md", "## Touch Set\n- `src/app.py`\n- `src/in_touch.py`\n")
    _git(wt, "push", "-q", "origin", "HEAD")
    _commit(wt, "src/app.py", "x=1\n")
    _commit(wt, "src/in_touch.py", "y=2\n")
    _commit(wt, "src/stray.py", "bad = 1\n")

    chk = _write_checkpoint(wt, "demo", plan_branch, current_stage="execute")
    intent = {"slug": "demo", "goal": "g", "scope": ["src/app.py"]}

    def fake_run(cmd: list[str], **_kw: object) -> subprocess.CompletedProcess[str]:
        if "format" in cmd:
            return subprocess.CompletedProcess(cmd, 1, "Would reformat: src/app.py\nWould reformat: src/stray.py\n", "")
        if "check" in cmd and "ruff" in cmd:
            return subprocess.CompletedProcess(cmd, 1, "src/in_touch.py:1:1: F401 unused\n", "")
        if "--version" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "3.10.2\n", "")
        if "prettier" in " ".join(cmd):
            return subprocess.CompletedProcess(cmd, 1, "[warn] plans/I-100-demo/P-200-NEW.md\n", "")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    refusal = resume_preflight.resume_preflight_refusal(wt, "demo", intent, chk, from_stage=None, run=fake_run)
    assert refusal is not None
    assert "src/stray.py" in refusal
    assert "plans/I-100-demo/P-200-NEW.md" in refusal
    assert "src/app.py" not in refusal
    assert "src/in_touch.py" not in refusal

    assert (
        resume_preflight.resume_preflight_refusal(
            wt,
            "demo",
            intent,
            chk,
            from_stage=None,
            accept_failures=("src/stray.py", "prettier"),
            run=fake_run,
        )
        is None
    )


def test_run_flow_invokes_resume_preflight_on_checkpoint_resume(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    wt = _make_repo(tmp_path / "flow-demo")
    plan_branch = "I-100-demo/P-200-OLD/_"
    _git(wt, "checkout", "-q", "-b", plan_branch)
    _commit(wt, "plans/I-100-demo/P-200-OLD.md", "## Touch Set\n- `src/app.py`\n")
    _git(wt, "push", "-q", "origin", "HEAD")
    _git(wt, "checkout", "-q", "main")
    _commit(wt, "src/app.py", "x = 2\n")
    _publish(wt)
    _git(wt, "checkout", "-q", plan_branch)

    chk = _write_checkpoint(wt, "demo", plan_branch, current_stage="execute")
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["src/app.py"]}), encoding="utf-8")

    state_dir = tmp_path / ".subagent"
    monkeypatch.setattr(rhf, "STATE_DIR", state_dir)
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda _w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda _a: {})
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    executed: list[Any] = []

    def fake_exec(cmd: list[str], **_kw: object) -> tuple[int, str]:
        executed.append(cmd)
        return 0, ""

    monkeypatch.setattr(rhf, "execute_flow_process", fake_exec)

    code = rhf.run_flow(intent_path, wt, "claude-agent", "claude-opus-5-5", checkpoint=chk)
    assert code == 2
    assert executed == []
    assert "Refused (plan-tip-ancestry)" in capsys.readouterr().err
    assert (state_dir / "flow_demo_resume_preflight.json").is_file()

    ok_code = rhf.run_flow(
        intent_path,
        wt,
        "claude-agent",
        "claude-opus-5-5",
        checkpoint=chk,
        accept_resume_failures=("plan-tip-ancestry",),
    )
    assert ok_code == 0
    assert len(executed) == 1


PLAN_BRANCH = "I-100-demo/P-200-OLD/_"
INTENT = {"slug": "demo", "goal": "g", "scope": ["src/app.py"]}


def _planned_flow(path: Path, touch_set: str = "## Touch Set\n- `src/app.py`\n- `src/planned.py`\n") -> Path:
    wt = _make_repo(path)
    _commit(wt, "src/planned.py", "a = 1\nb = 2\nc = 3\n")
    _publish(wt)
    _git(wt, "checkout", "-q", "-b", PLAN_BRANCH)
    _commit(wt, "plans/I-100-demo/P-200-OLD.md", touch_set)
    _git(wt, "push", "-q", "origin", "HEAD")
    _git(wt, "checkout", "-q", "main")
    return wt


def _publish_main(wt: Path) -> None:
    _publish(wt)
    _git(wt, "checkout", "-q", PLAN_BRANCH)


def _resume(wt: Path, state_dir: Path | None = None, **kwargs: Any) -> tuple[str | None, list[str]]:
    lines: list[str] = []
    chk = _write_checkpoint(wt, "demo", PLAN_BRANCH)
    refusal = resume_preflight.resume_preflight_refusal(
        wt, "demo", INTENT, chk, state_dir=state_dir, log=lines.append, **kwargs
    )
    return refusal, lines


def test_a_plan_behind_main_passes_when_no_new_commit_touches_a_planned_file(tmp_path: Path) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    first = _commit(wt, "src/other.py", "z = 1\n")
    second = _commit(wt, "holon-knowledge/ledger/plans.jsonl", "{}\n")
    _publish_main(wt)

    refusal, lines = _resume(wt, state_dir=tmp_path / "state")
    assert refusal is None
    assert len(lines) == 1
    assert "standing approval" in lines[0]
    assert first[:7] in lines[0] and second[:7] in lines[0]
    report = json.loads((tmp_path / "state" / "flow_demo_resume_preflight.json").read_text())
    assert report["standing_approvals"] == lines


@pytest.mark.parametrize("planned", ["src/app.py", "src/planned.py"])
def test_a_commit_on_main_that_touches_an_intent_or_plan_file_is_refused_by_name(tmp_path: Path, planned: str) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    harmless = _commit(wt, "src/other.py", "z = 1\n")
    touching = _commit(wt, planned, "x = 9\n")
    _publish_main(wt)

    refusal, lines = _resume(wt)
    assert refusal is not None
    assert "Refused (plan-tip-ancestry)" in refusal
    assert f"{planned} in {touching[:7]}" in refusal
    assert harmless[:7] not in refusal
    assert lines == []


def test_a_planned_file_that_main_renamed_is_refused(tmp_path: Path) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    _git(wt, "mv", "src/planned.py", "src/moved.py")
    _git(wt, "commit", "-q", "-m", "move")
    _publish_main(wt)
    refusal, _ = _resume(wt)
    assert refusal is not None
    assert "src/planned.py in" in refusal


def test_a_commit_on_origin_that_the_worktree_has_not_fetched_is_checked_too(tmp_path: Path) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    _with_origin(wt, tmp_path / "origin.git")
    _commit(wt, "src/other.py", "z = 1\n")
    known = _git(wt, "rev-parse", "HEAD").strip()
    touching = _commit(wt, "src/planned.py", "x = 9\n")
    _git(wt, "push", "-q", "origin", "main")
    _git(wt, "update-ref", "refs/remotes/origin/main", known)
    _git(wt, "checkout", "-q", PLAN_BRANCH)
    refusal, _ = _resume(wt)
    assert refusal is not None
    assert f"src/planned.py in {touching[:7]}" in refusal


def _with_origin(wt: Path, origin: Path) -> None:
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    _git(wt, "remote", "set-url", "origin", str(origin))
    _git(wt, "push", "-q", "origin", "main", PLAN_BRANCH)


def test_a_recorded_branch_missing_everywhere_names_its_backup_and_a_command_that_restores_it(tmp_path: Path) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    _with_origin(wt, tmp_path / "origin.git")
    tip = _git(wt, "rev-parse", PLAN_BRANCH).strip()
    _git(wt, "update-ref", "refs/backup/demo/P-200-OLD", tip)
    assert _resume(wt)[0] is None

    _git(wt, "push", "-q", "origin", "--delete", PLAN_BRANCH)
    _git(wt, "branch", "-q", "-D", PLAN_BRANCH)
    refusal, _ = _resume(wt, accept_failures=("recorded-branch-missing",))
    assert refusal is not None
    assert f"'{PLAN_BRANCH}', which exists neither locally nor on origin" in refusal
    assert "its backup is refs/backup/demo/P-200-OLD" in refusal

    subprocess.run(refusal.rpartition("restore it with: ")[2], shell=True, check=True)
    assert _git(wt, "ls-remote", "origin", f"refs/heads/{PLAN_BRANCH}").split()[0] == tip
    assert _resume(wt)[0] is None


def test_a_recorded_branch_that_is_only_local_is_refused_with_the_push_that_publishes_it(tmp_path: Path) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    _with_origin(wt, tmp_path / "origin.git")
    _git(wt, "push", "-q", "origin", "--delete", PLAN_BRANCH)
    refusal, _ = _resume(wt)
    assert refusal is not None
    assert "exists only locally; it has no backup ref" in refusal
    subprocess.run(refusal.rpartition("restore it with: ")[2], shell=True, check=True)
    assert _resume(wt)[0] is None


def test_a_missing_branch_that_this_start_retires_is_no_reason_to_refuse(tmp_path: Path) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    _with_origin(wt, tmp_path / "origin.git")
    _git(wt, "push", "-q", "origin", "--delete", PLAN_BRANCH)
    assert _resume(wt, retired=(PLAN_BRANCH,), from_stage="plan")[0] is None
    refusal, _ = _resume(wt, retired=(PLAN_BRANCH,))
    assert refusal is not None
    assert "recorded-branch-missing" in refusal


def test_an_unreachable_origin_is_the_reason_named_not_a_missing_branch(tmp_path: Path) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    _git(wt, "remote", "set-url", "origin", str(tmp_path / "gone.git"))
    refusal, _ = _resume(wt)
    assert refusal is not None
    assert "origin/main could not be fetched" in refusal
    assert "recorded-branch-missing" not in refusal


def _retiring_run(
    wt: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    env_error: Exception | None,
    retire: tuple[str, ...] = (PLAN_BRANCH,),
) -> tuple[int, list[list[str]]]:
    executed: list[list[str]] = []

    def fake_env(_agent: str) -> dict[str, str]:
        if env_error is not None:
            raise env_error
        return {}

    def fake_exec(cmd: list[str], **_kw: object) -> tuple[int, str]:
        executed.append(cmd)
        return 0, ""

    monkeypatch.setattr(rhf, "STATE_DIR", tmp_path / ".subagent")
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda _w: None)
    monkeypatch.setattr(rhf, "build_flow_env", fake_env)
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(rhf, "execute_flow_process", fake_exec)
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps(INTENT), encoding="utf-8")
    code = rhf.run_flow(
        intent_path,
        wt,
        "claude-agent",
        "claude-opus-5-5",
        from_stage="plan",
        checkpoint=_write_checkpoint(wt, "demo", PLAN_BRANCH),
        retire_plans=retire,
    )
    return code, executed


def _plan_refs(wt: Path) -> tuple[str, str, str]:
    checkpoint = wt / ".holon" / "flow" / "checkpoint-demo.json"
    return (
        _git(wt, "for-each-ref", f"refs/heads/{PLAN_BRANCH}", "refs/backup/"),
        _git(wt, "ls-remote", "origin", f"refs/heads/{PLAN_BRANCH}"),
        json.loads(checkpoint.read_text(encoding="utf-8"))["context"]["plan_branch"],
    )


def test_retire_plan_deletes_nothing_when_a_later_start_check_refuses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    _with_origin(wt, tmp_path / "origin.git")
    _write_checkpoint(wt, "demo", PLAN_BRANCH)
    before = _plan_refs(wt)
    assert before[0] and before[1]
    code, executed = _retiring_run(wt, tmp_path, monkeypatch, rhf.AuthRouteMissing("no route"))
    assert (code, executed) == (1, [])
    assert _plan_refs(wt) == before


def test_retire_plan_removes_the_branch_once_every_check_has_passed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    _with_origin(wt, tmp_path / "origin.git")
    _git(wt, "checkout", "-q", PLAN_BRANCH)
    code, executed = _retiring_run(wt, tmp_path, monkeypatch, None)
    assert code == 0
    assert len(executed) == 1
    local, remote, _ = _plan_refs(wt)
    assert "refs/heads/" not in local and "refs/backup/demo/P-200-OLD" in local
    assert remote == ""


def test_a_plan_branch_origin_will_not_delete_stays_in_place_and_stops_the_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    wt = _planned_flow(tmp_path / "flow-demo")
    origin = tmp_path / "origin.git"
    _with_origin(wt, origin)
    _git(origin, "config", "receive.denyDeletes", "true")
    code, executed = _retiring_run(wt, tmp_path, monkeypatch, None)
    assert (code, executed) == (2, [])
    local, remote, _ = _plan_refs(wt)
    assert "refs/heads/" in local and remote
    assert _git(wt, "symbolic-ref", "HEAD").strip() == "refs/heads/main"
