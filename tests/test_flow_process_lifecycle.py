import io
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import flow_recovery
import pytest
import run_holon_flow as rhf


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def _make_worktree(tmp_path: Path, slug: str = "demo") -> Path:
    wt = tmp_path / f"flow-{slug}"
    wt.mkdir(parents=True)
    _git(wt, "init", "-q", "-b", "main")
    return wt


def test_killed_wrapper_does_not_end_child_on_closed_pipe_and_preserves_engine_log(tmp_path: Path) -> None:
    engine_log = tmp_path / "flow-demo.engine.log"
    marker = tmp_path / "child-done.txt"
    pid_file = tmp_path / "child.pid"
    child_code = (
        "import pathlib, time\n"
        f"pathlib.Path({str(pid_file)!r}).write_text(str(__import__('os').getpid()))\n"
        "print('STAGE 1 started', flush=True)\n"
        "time.sleep(0.5)\n"
        "print('STILL ALIVE AFTER WRAPPER DEATH', flush=True)\n"
        f"pathlib.Path({str(marker)!r}).write_text('ok')\n"
    )
    wrapper_code = (
        "import pathlib, sys\n"
        "import flow_process\n"
        f"flow_process.execute_flow_process([sys.executable, '-c', {child_code!r}], "
        f"engine_log=pathlib.Path({str(engine_log)!r}))\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", wrapper_code],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    deadline = time.monotonic() + 10.0
    while time.monotonic() < deadline and not pid_file.is_file():
        time.sleep(0.05)
    assert pid_file.is_file()
    child_pid = int(pid_file.read_text())
    try:
        proc.kill()
        proc.wait(timeout=5)
        finish_by = time.monotonic() + 10.0
        while time.monotonic() < finish_by and not marker.is_file():
            time.sleep(0.05)
        assert marker.is_file()
        text = engine_log.read_text(encoding="utf-8")
        assert "STAGE 1 started" in text
        assert "STILL ALIVE AFTER WRAPPER DEATH" in text
    finally:
        if not flow_recovery.is_pid_dead(child_pid):
            os.kill(child_pid, signal.SIGKILL)


def test_broken_parent_stdout_pipe_disables_tee_echo_without_crashing(tmp_path: Path) -> None:
    log_path = tmp_path / "flow.log"

    class BrokenPipeStream(io.StringIO):
        def write(self, _text: str) -> int:
            raise BrokenPipeError("pipe closed")

        def flush(self) -> None:
            raise BrokenPipeError("pipe closed")

    with log_path.open("w", encoding="utf-8") as handle:
        tee = rhf.TimestampedLogTee(BrokenPipeStream(), handle, echo=True)
        tee.write("first line\n")
        tee.flush()
        tee.write("second line\n")
        tee.drain()
    content = log_path.read_text(encoding="utf-8")
    assert "first line" in content and "second line" in content


def test_sigterm_mid_stage_saves_interrupted_checkpoint_reaps_and_relaunch_resumes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    wt = _make_worktree(tmp_path, "sigdemo")
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "sigdemo", "goal": "g", "scope": ["a.py"]}), encoding="utf-8")
    (wt / "a.py").write_text("x = 1\n", encoding="utf-8")

    common_dir = wt / ".git"
    lock_file = common_dir / "holon-flow-run-sigdemo.lock"
    docker_calls: list[list[str]] = []

    def fake_docker(args: list[str]) -> subprocess.CompletedProcess[str]:
        docker_calls.append(args)
        if args[:2] == ["ps", "-aq"]:
            return subprocess.CompletedProcess(args, 0, stdout="cid-orphan-1\n", stderr="")
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    monkeypatch.setattr(flow_recovery, "_default_docker", fake_docker)
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda _w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda _a: {})
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})

    child_started = tmp_path / "started.flag"
    child_script = (
        "import json, os, pathlib, signal, sys, time\n"
        "signal.signal(signal.SIGTERM, lambda s, f: sys.exit(143))\n"
        f"pathlib.Path({str(lock_file)!r}).write_text(json.dumps("
        "{'pid': os.getpid(), 'host': __import__('socket').gethostname(), "
        "'started_at': '2026-12-01T00:00:00Z', 'slug': 'sigdemo', "
        f"'worktree': {str(wt)!r}, 'run_id': 'run-sig-1'}}))\n"
        "print('[2026-12-01T00:00:01Z] --> [Flow Engine] Entering stage: INTENT', flush=True)\n"
        "print('[2026-12-01T00:00:02Z] <-- [Flow Engine] Exited stage: INTENT (status=success)', flush=True)\n"
        "print('[2026-12-01T00:00:03Z] --> [Flow Engine] Entering stage: PLAN', flush=True)\n"
        f"pathlib.Path({str(child_started)!r}).write_text('ready')\n"
        "time.sleep(30)\n"
    )

    real_popen = subprocess.Popen

    def fake_popen(cmd: list[str], **kwargs: Any) -> subprocess.Popen[Any]:
        if cmd and cmd[0] == "holon":
            return real_popen([sys.executable, "-c", child_script], **kwargs)
        return real_popen(cmd, **kwargs)

    monkeypatch.setattr(rhf.subprocess, "Popen", fake_popen)

    def send_sigterm() -> None:
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline and not child_started.is_file():
            time.sleep(0.03)
        os.kill(os.getpid(), signal.SIGTERM)

    import threading

    trigger = threading.Thread(target=send_sigterm, daemon=True)
    trigger.start()
    outcome: dict[str, Any] = {}
    code = rhf.run_flow(intent, wt, "claude-agent", "claude-opus-5-5", outcome=outcome)
    trigger.join(timeout=5)

    assert code == 128 + signal.SIGTERM
    assert outcome.get("halt_kind") == "signal"
    chk = flow_recovery.checkpoint_file(wt, "sigdemo")
    assert chk.is_file()
    saved = json.loads(chk.read_text(encoding="utf-8"))
    assert saved["status"] == "interrupted"
    assert saved["completed_stages"] == ["intent"]
    assert saved["current_stage"] == "plan"
    assert ["ps", "-aq", "--filter", "label=holon.flow.run=run-sig-1"] in docker_calls
    assert ["rm", "-f", "cid-orphan-1"] in docker_calls

    seen_cmds: list[list[str]] = []

    def fake_exec(cmd: list[str], **_kw: object) -> tuple[int, str]:
        seen_cmds.append(cmd)
        return 0, ""

    monkeypatch.setattr(rhf, "execute_flow_process", fake_exec)
    relaunch_code = rhf.run_flow(intent, wt, "claude-agent", "claude-opus-5-5")
    assert relaunch_code == 0
    assert len(seen_cmds) == 1
    assert "--checkpoint" in seen_cmds[0]
    assert seen_cmds[0][seen_cmds[0].index("--checkpoint") + 1] == str(chk)


def test_reap_orphaned_containers_only_reaps_dead_holder_and_runs_on_next_launch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    wt = _make_worktree(tmp_path, "orphan")
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "orphan", "goal": "g", "scope": ["a.py"]}), encoding="utf-8")
    (wt / "a.py").write_text("x = 1\n", encoding="utf-8")
    lock_file = wt / ".git" / "holon-flow-run-orphan.lock"
    import socket

    lock_file.write_text(
        json.dumps(
            {
                "pid": 999999,
                "host": socket.gethostname(),
                "started_at": "2026-12-01T00:00:00Z",
                "slug": "orphan",
                "worktree": str(wt),
                "run_id": "dead-run-42",
            }
        ),
        encoding="utf-8",
    )

    other_lock = wt / ".git" / "holon-flow-run-liveother.lock"
    other_lock.write_text(
        json.dumps(
            {
                "pid": os.getpid(),
                "host": socket.gethostname(),
                "started_at": "2026-12-01T00:00:00Z",
                "slug": "liveother",
                "worktree": str(wt),
                "run_id": "live-run-99",
            }
        ),
        encoding="utf-8",
    )

    docker_calls: list[list[str]] = []

    def fake_docker(args: list[str]) -> subprocess.CompletedProcess[str]:
        docker_calls.append(args)
        if args[:2] == ["ps", "-aq"]:
            return subprocess.CompletedProcess(args, 0, stdout="dead-cid-1\ndead-cid-2\n", stderr="")
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    assert flow_recovery.reap_orphaned_containers(wt, "liveother", docker_run=fake_docker) == []
    assert docker_calls == []

    monkeypatch.setattr(flow_recovery, "_default_docker", fake_docker)
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda _w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda _a: {})
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(rhf, "execute_flow_process", lambda cmd, **_kw: (0, ""))

    assert rhf.run_flow(intent, wt, "claude-agent", "claude-opus-5-5") == 0
    assert ["ps", "-aq", "--filter", "label=holon.flow.run=dead-run-42"] in docker_calls
    assert ["stop", "--time", "5", "dead-cid-1", "dead-cid-2"] in docker_calls
    assert ["rm", "-f", "dead-cid-1", "dead-cid-2"] in docker_calls
    assert all("live-run-99" not in " ".join(c) for c in docker_calls)


def test_0605_detach_returns_quickly_prints_pid_and_log_and_child_survives_parent_exit(tmp_path: Path) -> None:
    log_path = tmp_path / "todo" / "flow-detach.log"
    marker = tmp_path / "child-finished.txt"
    pid_out = tmp_path / "child.pid"
    fake_wrapper = tmp_path / "fake_wrapper.py"
    fake_wrapper.write_text(
        "import os, pathlib, sys, time\n"
        f"pathlib.Path({str(pid_out)!r}).write_text(str(os.getpid()))\n"
        "time.sleep(0.3)\n"
        "val = os.environ.get('HOLON_FLOW_DETACHED', '') + ':' + ' '.join(sys.argv[1:])\n"
        f"pathlib.Path({str(marker)!r}).write_text(val)\n",
        encoding="utf-8",
    )
    parent_code = (
        "import pathlib, sys\n"
        "import flow_process\n"
        f"pid = flow_process.detach_flow_process(pathlib.Path({str(fake_wrapper)!r}), "
        f"['intent.json', '--detach', '--issue', '0605'], pathlib.Path({str(log_path)!r}))\n"
        "print(f'pid={pid}', flush=True)\n"
    )
    start = time.monotonic()
    done = subprocess.run(
        [sys.executable, "-c", parent_code],
        capture_output=True,
        text=True,
        timeout=600,
        check=True,
    )
    elapsed = time.monotonic() - start
    assert elapsed < 5.0
    assert "pid=" in done.stdout
    child_pid = int(done.stdout.strip().split("pid=", 1)[1])
    try:
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline and not marker.is_file():
            time.sleep(0.05)
        assert marker.is_file()
        assert marker.read_text(encoding="utf-8") == "1:intent.json --issue 0605"
    finally:
        if not flow_recovery.is_pid_dead(child_pid):
            os.kill(child_pid, signal.SIGKILL)


def test_0605_wrapper_subprocess_refuses_foreground_tty_and_allows_dry_run(tmp_path: Path) -> None:
    import pty
    import threading

    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "fgdemo", "goal": "g"}), encoding="utf-8")
    wrapper = Path(rhf.__file__).resolve()
    master, slave = pty.openpty()
    output_chunks: list[bytes] = []

    def drain_pty() -> None:
        while True:
            try:
                chunk = os.read(master, 4096)
            except OSError:
                break
            if not chunk:
                break
            output_chunks.append(chunk)

    reader = threading.Thread(target=drain_pty, daemon=True)
    reader.start()
    try:
        proc = subprocess.Popen(
            [sys.executable, str(wrapper), str(intent), "--model", "m"],
            stdin=slave,
            stdout=slave,
            stderr=slave,
            close_fds=True,
        )
    finally:
        os.close(slave)
    try:
        returncode = proc.wait(timeout=15)
        reader.join(timeout=2)
    finally:
        os.close(master)
    text = b"".join(output_chunks).decode("utf-8", errors="replace")
    assert returncode == 2
    assert "Refusing a foreground TTY flow run" in text

    dry = subprocess.run(
        [sys.executable, str(wrapper), str(intent), "--model", "m", "--dry-run"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert "Refusing a foreground TTY flow run" not in dry.stderr


def test_0477_relaunch_without_checkpoint_resumes_overlap_parked_and_failed_checkpoints(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    main_wt = tmp_path / "apps" / "holon-agentic-coder" / "main"
    main_wt.mkdir(parents=True)
    wt = _make_worktree(tmp_path / "apps" / "holon-agentic-coder", "split-cal")
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "split-cal", "goal": "g", "scope": ["a.py"]}), encoding="utf-8")
    (wt / "a.py").write_text("x = 1\n", encoding="utf-8")
    chk = flow_recovery.checkpoint_file(wt, "split-cal")
    chk.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda _w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda _a: {})
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})

    seen_cmds: list[list[str]] = []

    def fake_exec(cmd: list[str], **_kw: object) -> tuple[int, str]:
        seen_cmds.append(cmd)
        return 0, ""

    monkeypatch.setattr(rhf, "execute_flow_process", fake_exec)

    chk.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "intent_slug": "split-cal",
                "current_stage": "execute",
                "completed_stages": ["intent", "plan"],
                "admission": {"state": "blocked", "blocked_by": [{"kind": "pull_request", "number": 315}]},
            }
        ),
        encoding="utf-8",
    )
    assert rhf.run_flow(intent, main_wt, "claude-agent", "claude-opus-5-5") == 0
    assert "--checkpoint" in seen_cmds[0]
    assert seen_cmds[0][seen_cmds[0].index("--checkpoint") + 1] == str(chk)

    seen_cmds.clear()
    chk.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "intent_slug": "split-cal",
                "current_stage": "plan",
                "completed_stages": ["intent"],
            }
        ),
        encoding="utf-8",
    )
    assert rhf.run_flow(intent, main_wt, "claude-agent", "claude-opus-5-5") == 0
    assert "--checkpoint" in seen_cmds[0]

    seen_cmds.clear()
    chk.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "intent_slug": "split-cal",
                "current_stage": "completed",
                "completed_stages": ["intent", "plan", "execute", "review", "calibrate"],
            }
        ),
        encoding="utf-8",
    )
    assert rhf.run_flow(intent, main_wt, "claude-agent", "claude-opus-5-5") == 0
    assert "--checkpoint" not in seen_cmds[0]


def test_record_active_run_id_writes_to_harness_state_dir_not_worktree_holon_and_reads_legacy(
    tmp_path: Path,
) -> None:
    wt = _make_worktree(tmp_path, "rec")
    state_dir = tmp_path / ".subagent"
    lock_file = wt / ".git" / "holon-flow-run-rec.lock"
    lock_file.write_text(
        json.dumps({"pid": 999997, "slug": "rec", "run_id": "run-rec-1"}),
        encoding="utf-8",
    )

    recorded = flow_recovery.record_active_run_id(wt, "rec", 999997, state_dir=state_dir)
    assert recorded == "run-rec-1"
    assert not flow_recovery.legacy_run_record_path(wt, "rec").exists()
    assert not (wt / ".holon").exists()
    new_record = flow_recovery.run_record_path(wt, "rec", state_dir=state_dir)
    assert new_record.is_file()
    assert json.loads(new_record.read_text(encoding="utf-8"))["run_id"] == "run-rec-1"

    lock_file.unlink()
    assert flow_recovery.dead_run_ids(wt, "rec", target_pid=999997, state_dir=state_dir) == ["run-rec-1"]
    flow_recovery.clear_run_record(wt, "rec", state_dir=state_dir)
    assert not new_record.exists()

    legacy = flow_recovery.legacy_run_record_path(wt, "rec")
    legacy.parent.mkdir(parents=True)
    legacy.write_text(json.dumps({"pid": 999996, "run_id": "legacy-run-2", "slug": "rec"}), encoding="utf-8")
    assert flow_recovery.dead_run_ids(wt, "rec", target_pid=999996, state_dir=state_dir) == ["legacy-run-2"]
    flow_recovery.clear_run_record(wt, "rec", state_dir=state_dir)
    assert not legacy.exists()


def test_running_flow_writes_nothing_to_worktree_holon_during_execution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import host_sleep

    wt = _make_worktree(tmp_path, "noguard")
    (wt / ".holon" / "flow").mkdir(parents=True)
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "noguard", "goal": "g", "scope": ["a.py"]}), encoding="utf-8")
    (wt / "a.py").write_text("x = 1\n", encoding="utf-8")

    lock_file = wt / ".git" / "holon-flow-run-noguard.lock"
    child_script = (
        "import json, os, pathlib, time\n"
        f"pathlib.Path({str(lock_file)!r}).write_text(json.dumps("
        "{'pid': os.getpid(), 'host': __import__('socket').gethostname(), "
        "'slug': 'noguard', 'run_id': 'run-noguard-1'}))\n"
        "time.sleep(1.3)\n"
    )
    real_popen = subprocess.Popen

    def fake_popen(cmd: list[str], **kwargs: Any) -> subprocess.Popen[Any]:
        if cmd and cmd[0] == "holon":
            return real_popen([sys.executable, "-c", child_script], **kwargs)
        return real_popen(cmd, **kwargs)

    monkeypatch.setattr(rhf.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda _w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda _a: {})
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    tick_snapshots: list[bool] = []

    class FastHeartbeat(host_sleep.FlowHeartbeat):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            kwargs.setdefault("interval_seconds", 0.1)
            super().__init__(*args, **kwargs)

        def tick(self) -> None:
            super().tick()
            tick_snapshots.append((tmp_path / ".subagent" / "runs" / "run-noguard.json").is_file())

    monkeypatch.setattr(rhf, "FlowHeartbeat", FastHeartbeat)

    holon_before = sorted(p.relative_to(wt).as_posix() for p in (wt / ".holon").rglob("*"))
    rc = rhf.run_flow(intent, wt, "claude-agent", "claude-opus-5-5")
    holon_after = sorted(p.relative_to(wt).as_posix() for p in (wt / ".holon").rglob("*"))
    assert rc == 0
    assert holon_before == holon_after == [".holon/flow"]
    assert any(tick_snapshots)
    state = json.loads((tmp_path / ".subagent" / "flow_noguard_state.json").read_text(encoding="utf-8"))
    assert state["status"] == "running"
    assert state["heartbeat_at"]
    assert not (tmp_path / ".subagent" / "runs" / "run-noguard.json").exists()
