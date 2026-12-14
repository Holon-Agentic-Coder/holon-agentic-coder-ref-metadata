import json
import subprocess
from pathlib import Path

import flow_docker
import pytest
import run_holon_flow as rhf


def test_0466_stage_needs_docker_includes_calibrate_and_skips_completed() -> None:
    for stage in ("intent", "plan", "execute", "review", "calibrate", None):
        assert flow_docker.stage_needs_docker(stage)
    assert not flow_docker.stage_needs_docker("completed")


def test_0466_resolve_flow_stage_reads_from_stage_and_checkpoint(tmp_path: Path) -> None:
    wt = tmp_path / "flow-demo"
    chk = wt / ".holon" / "flow" / "checkpoint-demo.json"
    chk.parent.mkdir(parents=True)
    chk.write_text(json.dumps({"completed_stages": ["intent", "plan", "execute", "review"]}), encoding="utf-8")

    assert flow_docker.resolve_flow_stage(wt, "demo", "review", chk) == "review"
    assert flow_docker.resolve_flow_stage(wt, "demo", None, chk) == "calibrate"
    assert flow_docker.resolve_flow_stage(wt, "demo", None, None) == "calibrate"
    assert flow_docker.resolve_flow_stage(wt, "missing", None, None) == "intent"


def test_0466_wait_for_docker_daemon_retries_and_succeeds_for_calibrate() -> None:
    now = [0.0]
    sleeps: list[float] = []
    attempts = [0]
    warnings: list[str] = []
    infos: list[str] = []

    def probe() -> tuple[bool, str]:
        attempts[0] += 1
        if attempts[0] < 3:
            return False, "Cannot connect to the Docker daemon"
        return True, ""

    def fake_sleep(dt: float) -> None:
        sleeps.append(dt)
        now[0] += dt

    ready, err = flow_docker.wait_for_docker_daemon(
        stage="calibrate",
        timeout=300.0,
        poll=15.0,
        sleep=fake_sleep,
        clock=lambda: now[0],
        log=infos.append,
        warn=warnings.append,
        probe=probe,
    )
    assert ready and err is None
    assert attempts[0] == 3
    assert sleeps == [15.0, 15.0]
    assert any("calibrate" in w for w in warnings)
    assert any("Docker daemon is running again" in i for i in infos)


def test_0466_wait_for_docker_daemon_timeout_names_stage() -> None:
    now = [0.0]
    sleeps: list[float] = []

    def fake_sleep(dt: float) -> None:
        sleeps.append(dt)
        now[0] += dt

    ready, err = flow_docker.wait_for_docker_daemon(
        stage="calibrate",
        timeout=40.0,
        poll=15.0,
        sleep=fake_sleep,
        clock=lambda: now[0],
        log=lambda _m: None,
        warn=lambda _m: None,
        probe=lambda: (False, "is the docker daemon running?"),
    )
    assert not ready and err is not None
    assert "calibrate" in err and "--from-stage calibrate" in err
    assert sleeps == [15.0, 15.0, 10.0]


def test_0466_run_prerequisites_check_retries_docker_and_exits_with_stage_name(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / ".git").mkdir()
    monkeypatch.setattr(rhf.shutil, "which", lambda name: "/usr/local/bin/holon")
    monkeypatch.setattr(
        rhf,
        "wait_for_docker_daemon",
        lambda **kw: (False, f"Docker daemon failed before stage '{kw.get('stage')}'"),
    )
    with pytest.raises(SystemExit) as stopped:
        rhf.run_prerequisites_check(tmp_path, stage="calibrate")
    assert stopped.value.code == 1
    assert "calibrate" in capsys.readouterr().err


def test_0466_run_flow_waits_for_docker_mid_run_and_resumes_from_checkpoint(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["src/a.py (new)"]}), encoding="utf-8")
    worktree = tmp_path / "flow-demo"
    (worktree / ".git").mkdir(parents=True)
    chk = worktree / ".holon/flow/checkpoint-demo.json"
    chk.parent.mkdir(parents=True)
    chk.write_text(json.dumps({"completed_stages": ["intent", "plan", "execute", "review"]}), encoding="utf-8")

    runs: list[list[str]] = []
    waited_stages: list[str | None] = []
    results = iter([(1, "Cannot connect to the Docker daemon at unix:///var/run/docker.sock."), (0, "ok")])

    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda _a: {})
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})

    def fake_wait(**kw: object) -> tuple[bool, str | None]:
        waited_stages.append(str(kw.get("stage")) if kw.get("stage") is not None else None)
        return True, None

    def fake_exec(cmd: list[str], **_kw: object) -> tuple[int, str]:
        runs.append(cmd)
        return next(results)

    monkeypatch.setattr(rhf, "wait_for_docker_daemon", fake_wait)
    monkeypatch.setattr(rhf, "execute_flow_process", fake_exec)
    monkeypatch.setattr(
        rhf.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a[0], 0, stdout="", stderr="")
    )

    rc = rhf.run_flow(intent, worktree, "claude-agent", "claude-opus-5-5", from_stage="calibrate")
    assert rc == 0
    assert waited_stages == ["calibrate"]
    assert len(runs) == 2
    assert runs[1][runs[1].index("--checkpoint") + 1] == str(chk)
