import io
import json
import os
import signal
import socket
import subprocess
from pathlib import Path

import flow_control
import flow_registry
import pytest
import run_holon_flow as rhf


def test_0396_active_runner_refusal_detects_live_claim_and_live_engine_lock_with_containers(
    tmp_path: Path,
) -> None:
    state_dir = tmp_path / ".subagent"
    wt = tmp_path / "flow-demo"
    wt.mkdir()
    subprocess.run(["git", "-C", str(wt), "init", "-q"], check=True)

    flow_registry.claim_flow(
        state_dir,
        "demo",
        pid=4321,
        environ={"ANTIGRAVITY_CONVERSATION_ID": "conv-a"},
        is_dead=lambda p: p != 4321,
    )
    refusal = flow_control.active_runner_refusal(wt, "demo", state_dir, current_pid=9999, is_dead=lambda p: p != 4321)
    assert refusal is not None and "pid=4321" in refusal

    flow_registry.release_flow_claim(state_dir, "demo", pid=4321)
    lock_file = wt / ".git" / "holon-flow-run-demo.lock"
    lock_file.write_text(
        json.dumps({"pid": 5678, "host": socket.gethostname(), "run_id": "run-5678"}),
        encoding="utf-8",
    )
    lock_refusal = flow_control.active_runner_refusal(
        wt,
        "demo",
        state_dir,
        current_pid=9999,
        docker_run=lambda args: subprocess.CompletedProcess(args, 0, stdout="cid-1\n", stderr=""),
        is_dead=lambda p: p != 5678,
    )
    assert lock_refusal is not None and "pid=5678" in lock_refusal and "cid-1" in lock_refusal


def test_0396_run_flow_refuses_duplicate_active_runner_before_preflight(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_dir = tmp_path / ".subagent"
    monkeypatch.setenv("HOLON_FLOW_STATE_DIR", str(state_dir))
    flow_registry.claim_flow(state_dir, "demo", pid=7777, is_dead=lambda _p: False)
    monkeypatch.setattr(flow_control.flow_recovery, "is_pid_dead", lambda p: p != 7777)

    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["src/a.py (new)"]}), encoding="utf-8")
    wt = tmp_path / "flow-demo"
    wt.mkdir()
    subprocess.run(["git", "-C", str(wt), "init", "-q"], check=True)

    called: list[str] = []
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda _w: called.append("prereq"))

    rc = rhf.run_flow(intent, wt, "claude-agent", "claude-opus-5-5")
    assert rc == 2
    assert called == []
    assert "already running" in capsys.readouterr().err


def test_0396_list_attach_and_stop_supervised_flows(tmp_path: Path) -> None:
    state_dir = tmp_path / ".subagent"
    log_path = tmp_path / "todo" / "flow-alpha.log"
    log_path.parent.mkdir(parents=True)
    log_path.write_text("line1\nline2\nline3\n", encoding="utf-8")

    flow_registry.claim_flow(
        state_dir,
        "alpha",
        pid=8888,
        issue="holon-agentic-coder#396",
        log_path=log_path,
        environ={"ANTIGRAVITY_CONVERSATION_ID": "agy-9"},
        is_dead=lambda p: p != 8888,
    )
    state_dir.mkdir(parents=True, exist_ok=True)
    (state_dir / "flow_beta_state.json").write_text(
        json.dumps({"slug": "beta", "status": "completed", "pid": 1111, "pr_number": 99}),
        encoding="utf-8",
    )

    entries = flow_control.list_supervised_flows(state_dir, root=tmp_path, is_dead=lambda p: p != 8888)
    assert [e["slug"] for e in entries] == ["alpha", "beta"]
    assert entries[0]["alive"] is True and entries[0]["runtime"] == "antigravity"
    assert entries[1]["alive"] is False and entries[1]["pr_number"] == 99

    out = io.StringIO()
    polls = [0]

    def dead_after_poll(pid: int) -> bool:
        assert pid == 8888
        polls[0] += 1
        if polls[0] == 3:
            with log_path.open("a", encoding="utf-8") as handle:
                handle.write("line4\n")
        return polls[0] >= 4

    rc = flow_control.attach_flow_log(
        state_dir,
        "alpha",
        root=tmp_path,
        follow=True,
        tail_lines=2,
        out=out,
        poll_seconds=0.0,
        sleep=lambda _s: None,
        is_dead=dead_after_poll,
    )
    assert rc == 0
    assert out.getvalue() == "line2\nline3\nline4\n"

    signaled: list[tuple[int, int]] = []
    dead = [False]

    def fake_kill(pid: int, sig: int) -> None:
        signaled.append((pid, sig))
        dead[0] = True

    ok, msg = flow_control.stop_supervised_flow(
        state_dir,
        "alpha",
        wait_seconds=1.0,
        kill_fn=fake_kill,
        is_dead=lambda _p: dead[0],
        sleep=lambda _s: None,
    )
    assert ok and signaled == [(8888, signal.SIGTERM)] and "Stopped flow 'alpha'" in msg


def test_0396_cli_list_attach_stop_via_run_holon_flow_and_flow_control(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_dir = tmp_path / ".subagent"
    monkeypatch.setenv("HOLON_FLOW_STATE_DIR", str(state_dir))
    log_path = tmp_path / "todo" / "flow-gamma.log"
    log_path.parent.mkdir(parents=True)
    log_path.write_text("hello gamma\n", encoding="utf-8")
    flow_registry.claim_flow(
        state_dir,
        "gamma",
        pid=os.getpid(),
        log_path=log_path,
        is_dead=lambda _p: False,
    )

    assert flow_control.main(["--state-dir", str(state_dir), "list", "--json"]) == 0
    listed = json.loads(capsys.readouterr().out)
    assert listed[0]["slug"] == "gamma"

    assert flow_control.main(["--state-dir", str(state_dir), "attach", "gamma", "--no-follow"]) == 0
    assert "hello gamma" in capsys.readouterr().out

    with pytest.raises(SystemExit) as list_exit:
        monkeypatch.setattr(rhf.sys, "argv", ["run_holon_flow.py", "--list"])
        rhf.main()
    assert list_exit.value.code == 0
    assert "gamma: status=running" in capsys.readouterr().out


def test_0390_main_refuses_duplicate_active_runner_without_writing_flow_log(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_dir = tmp_path / ".subagent"
    log_dir = tmp_path / "todo"
    log_dir.mkdir(parents=True)
    live_log = log_dir / "flow-demo.log"
    live_log.write_text("existing log line\n", encoding="utf-8")

    monkeypatch.setenv("HOLON_FLOW_STATE_DIR", str(state_dir))
    monkeypatch.setattr(rhf, "LOG_DIR", log_dir)
    monkeypatch.setattr(flow_control.flow_recovery, "is_pid_dead", lambda p: p != 7777)
    flow_registry.claim_flow(state_dir, "demo", pid=7777, is_dead=lambda _p: False)

    intent = tmp_path / "intent-0390-demo.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["src/a.py (new)"]}), encoding="utf-8")
    wt = tmp_path / "flow-demo"
    wt.mkdir()
    subprocess.run(["git", "-C", str(wt), "init", "-q"], check=True)

    monkeypatch.setattr(
        rhf.sys,
        "argv",
        [
            "run_holon_flow.py",
            str(intent),
            "--target-worktree",
            str(wt),
            "--agent",
            "antigravity-agent",
            "--model",
            "gemini-4-neon",
        ],
    )
    with pytest.raises(SystemExit) as exc:
        rhf.main()
    assert exc.value.code == 2
    assert "already running" in capsys.readouterr().err
    assert live_log.read_text(encoding="utf-8") == "existing log line\n"
