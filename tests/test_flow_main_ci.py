import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import flow_main_ci  # noqa: E402
import run_holon_flow  # noqa: E402

REPO = "Holon-Agentic-Coder/holon-agentic-coder"
HEAD = "a" * 40
RED = [{"name": "Test - Integration", "status": "completed", "conclusion": "failure"}]
GREEN = [{"name": "Test - Integration", "status": "completed", "conclusion": "success"}]
PENDING = [{"name": "Test - Integration", "status": "in_progress", "conclusion": None}]


def fake_api(runs):
    def api(path):
        if path == f"repos/{REPO}/commits/main":
            return {"sha": HEAD}
        if path == f"repos/{REPO}/commits/{HEAD}/check-runs?per_page=100":
            return {"check_runs": runs}
        raise AssertionError(path)

    return api


def write_bean(beans, number, status="in-progress", priority="critical"):
    beans.mkdir(exist_ok=True)
    path = beans / f"holon-agentic-coder-ref-metadata-{number}--hac-main-red.md"
    path.write_text(f"---\nstatus: {status}\ntype: bug\npriority: {priority}\n---\n")
    return path


def refusal(runs, tmp_path, fix_bean=None, **kwargs):
    return flow_main_ci.main_red_refusal(
        REPO, fix_bean, api=fake_api(runs), beans_dir=tmp_path / ".beans", sleep=lambda s: None, **kwargs
    )


def test_a_red_main_refuses_and_names_the_failing_jobs(tmp_path):
    message = refusal(RED, tmp_path)
    assert "is red" in message
    assert "Test - Integration" in message
    assert HEAD[:8] in message
    assert "--main-red-fix" in message


def test_a_green_main_passes(tmp_path):
    assert refusal(GREEN, tmp_path) is None


def test_a_main_still_pending_at_the_deadline_refuses(tmp_path):
    ticks = iter(range(0, 10_000, 600))
    message = refusal(PENDING, tmp_path, timeout=900, clock=lambda: next(ticks))
    assert "pending" in message


def test_a_main_that_settles_green_while_waiting_passes(tmp_path):
    states = iter([PENDING, GREEN])

    def api(path):
        if path.endswith("/commits/main"):
            return {"sha": HEAD}
        return {"check_runs": next(states)}

    assert flow_main_ci.main_red_refusal(REPO, None, api=api, beans_dir=tmp_path, sleep=lambda s: None) is None


def test_the_main_red_fix_flow_launches_on_a_red_main(tmp_path):
    write_bean(tmp_path / ".beans", "0727")
    assert refusal(RED, tmp_path, fix_bean="0727") is None


@pytest.mark.parametrize(
    ("status", "priority"), [("completed", "critical"), ("scrapped", "critical"), ("in-progress", "high")]
)
def test_the_exemption_needs_an_open_critical_bean(tmp_path, status, priority):
    write_bean(tmp_path / ".beans", "0727", status=status, priority=priority)
    message = refusal(RED, tmp_path, fix_bean="0727")
    assert "0727" in message
    assert "open critical" in message


def test_the_exemption_needs_an_existing_bean(tmp_path):
    assert "0999" in refusal(RED, tmp_path, fix_bean="0999")


def test_an_unreadable_main_ci_fails_closed(tmp_path):
    def api(path):
        raise subprocess.CalledProcessError(1, ["gh", "api", path])

    message = flow_main_ci.main_red_refusal(REPO, None, api=api, beans_dir=tmp_path)
    assert "could not read" in message


@pytest.mark.parametrize(
    "url",
    [
        "git@github.com:Holon-Agentic-Coder/holon-agentic-coder.git",
        "https://github.com/Holon-Agentic-Coder/holon-agentic-coder.git",
        "https://github.com/Holon-Agentic-Coder/holon-agentic-coder",
        "ssh://git@github.com/Holon-Agentic-Coder/holon-agentic-coder.git",
    ],
)
def test_the_github_repository_is_read_from_origin(tmp_path, url):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "remote", "add", "origin", url], check=True)
    assert flow_main_ci.github_repo(tmp_path) == REPO


def test_a_worktree_without_a_github_origin_has_no_repository(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    assert flow_main_ci.github_repo(tmp_path) is None


def red_main_run(tmp_path, monkeypatch, gate=lambda worktree, fix_bean: f"main is red ({fix_bean})", **kwargs):
    launched = []
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["a.py"]}))
    monkeypatch.setattr(run_holon_flow, "main_ci_refusal", gate)
    monkeypatch.setattr(
        run_holon_flow, "resolve_flow_worktree", lambda *a, **k: launched.append("worktree") or tmp_path
    )
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", lambda *a, **k: launched.append("run") or (0, ""))
    return run_holon_flow.run_flow(intent, tmp_path, "claude-agent", "claude-opus-5-5", **kwargs), launched


@pytest.mark.parametrize(
    "kwargs",
    [{}, {"checkpoint": Path("checkpoint-demo.json")}, {"from_stage": "review"}, {"main_red_fix": "0727"}],
)
def test_run_flow_refuses_a_red_main_before_any_work_on_launch_and_resume(tmp_path, monkeypatch, kwargs):
    code, launched = red_main_run(tmp_path, monkeypatch, **kwargs)
    assert code == 2
    assert launched == []


def test_run_flow_launches_when_the_main_ci_gate_passes(tmp_path, monkeypatch):
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    code, launched = red_main_run(tmp_path, monkeypatch, gate=lambda worktree, fix_bean: None)
    assert launched == ["worktree", "run"]


def test_the_command_line_forwards_main_red_fix(tmp_path, monkeypatch):
    seen = {}
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g"}))
    monkeypatch.setattr(run_holon_flow, "run_flow", lambda **kwargs: seen.update(kwargs) or 2)
    argv = ["run_holon_flow.py", str(intent), "--main-red-fix", "0727", "--dry-run"]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit):
        run_holon_flow.main()
    assert seen["main_red_fix"] == "0727"
