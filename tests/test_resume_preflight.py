import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
FLOW_SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
for _path in (SCRIPTS, FLOW_SCRIPTS):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import resume_preflight  # noqa: E402
import run_holon_flow as rhf  # noqa: E402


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
    _git(path, "update-ref", "refs/remotes/origin/main", "HEAD")
    return path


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

    _git(wt, "checkout", "-q", "main")
    new_main = _commit(wt, "README.md", "new main commit\n")
    _git(wt, "update-ref", "refs/remotes/origin/main", new_main)
    _git(wt, "checkout", "-q", plan_branch)

    chk = _write_checkpoint(wt, "demo", plan_branch, current_stage="execute")
    state_dir = tmp_path / ".subagent"
    intent = {"slug": "demo", "goal": "g", "scope": ["src/app.py"]}

    refusal = resume_preflight.resume_preflight_refusal(wt, "demo", intent, chk, from_stage=None, state_dir=state_dir)
    assert refusal is not None
    assert "Refused (plan-tip-ancestry)" in refusal
    assert "re-cut" in refusal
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
    _git(wt, "update-ref", "refs/remotes/origin/main", "HEAD")

    plan_branch = "I-100-demo/P-200-NEW/_"
    _git(wt, "checkout", "-q", "-b", plan_branch)
    _commit(wt, "plans/I-100-demo/P-200-NEW.md", "## Touch Set\n- `src/app.py`\n- `src/in_touch.py`\n")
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
    _git(wt, "checkout", "-q", "main")
    new_main = _commit(wt, "README.md", "main moved\n")
    _git(wt, "update-ref", "refs/remotes/origin/main", new_main)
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
