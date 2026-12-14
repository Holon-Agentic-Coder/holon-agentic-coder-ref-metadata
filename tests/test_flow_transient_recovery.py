from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import flow_transient_recovery as ftr
import pytest
import run_holon_flow as rhf


def _cp(args: list[str], rc: int = 0, stdout: str = "", stderr: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(["gh", *args], rc, stdout=stdout, stderr=stderr)


def _setup_flow(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> tuple[Path, Path]:
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo-transient", "goal": "g", "scope": ["a.py"]}), encoding="utf-8")
    worktree = tmp_path / "flow-demo-transient"
    (worktree / ".git").mkdir(parents=True)
    (worktree / "a.py").write_text("x = 1\n", encoding="utf-8")
    chk = worktree / ".holon" / "flow" / "checkpoint-demo-transient.json"
    chk.parent.mkdir(parents=True)
    chk.write_text(
        json.dumps({"completed_stages": ["intent", "plan", "execute"], "current_stage": "review"}),
        encoding="utf-8",
    )
    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    return intent, worktree


def test_recovers_gha_cache_not_found_and_reruns_failed_ci(tmp_path: Path) -> None:
    calls: list[list[str]] = []
    polls = iter(
        [
            json.dumps({"status": "in_progress", "conclusion": None}),
            json.dumps({"status": "completed", "conclusion": "success"}),
        ]
    )

    def fake_gh(args: list[str], _cwd: Path) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        if args[:3] == ["run", "rerun", "123456"]:
            return _cp(args, 0, "requested rerun")
        if args[:3] == ["run", "view", "123456"] and "--json" in args:
            return _cp(args, 0, next(polls))
        return _cp(args, 1, stderr="unexpected call")

    sleeps: list[float] = []
    output = (
        "Entering stage: review\n"
        "[Review Loop] CI failed at https://github.com/Org/Repo/actions/runs/123456\n"
        "Docker Build/build: ERROR: not_found: cache export failed\n"
    )
    res = ftr.attempt_transient_recovery(
        output,
        worktree=tmp_path,
        retries_used=0,
        gh_runner=fake_gh,
        wait_timeout=120.0,
        poll_interval=15.0,
        sleep=sleeps.append,
    )
    assert res.should_retry is True
    assert res.reason == "gha_cache_not_found"
    assert res.from_stage == "review"
    assert res.run_id == "123456"
    assert ["run", "rerun", "123456", "--failed"] in calls
    assert sleeps == [15.0]


def test_recovers_capacity_cancelled_zero_step_job_via_gh_inspection(tmp_path: Path) -> None:
    calls: list[list[str]] = []

    def fake_gh(args: list[str], _cwd: Path) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        if args[:2] == ["run", "list"]:
            return _cp(args, 0, json.dumps([{"databaseId": 778899, "status": "completed", "conclusion": "cancelled"}]))
        if args[:3] == ["run", "view", "778899"] and "conclusion,jobs" in args:
            return _cp(
                args,
                0,
                json.dumps(
                    {"conclusion": "cancelled", "jobs": [{"name": "macOS", "conclusion": "cancelled", "steps": []}]}
                ),
            )
        if args[:3] == ["run", "rerun", "778899"]:
            return _cp(args, 0)
        if args[:3] == ["run", "view", "778899"] and "status,conclusion" in args:
            return _cp(args, 0, json.dumps({"status": "completed", "conclusion": "success"}))
        return _cp(args, 1)

    res = ftr.attempt_transient_recovery(
        "Entering stage: review\n[Review Loop] CI failed.\n",
        worktree=tmp_path,
        retries_used=0,
        gh_runner=fake_gh,
    )
    assert res.should_retry is True
    assert res.reason == "capacity_cancelled_zero_step"
    assert res.from_stage == "review"
    assert res.run_id == "778899"
    assert ["run", "rerun", "778899", "--failed"] in calls


def test_recovers_resolver_connection_error_without_and_with_ci_run(tmp_path: Path) -> None:
    calls: list[list[str]] = []

    def no_runs_gh(args: list[str], _cwd: Path) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        return _cp(args, 0, "[]")

    res = ftr.attempt_transient_recovery(
        "Entering stage: review\n[Review Loop] resolver exited: Connection error.\n",
        worktree=tmp_path,
        retries_used=0,
        gh_runner=no_runs_gh,
    )
    assert res.should_retry is True
    assert res.reason == "connection_error"
    assert res.from_stage == "review"
    assert not any(c[:2] == ["run", "rerun"] for c in calls)

    rerun_calls: list[list[str]] = []

    def mixed_gh(args: list[str], _cwd: Path) -> subprocess.CompletedProcess[str]:
        rerun_calls.append(args)
        if "--log-failed" in args:
            return _cp(args, 0, "Docker Build/build: ERROR: not_found\n")
        if "conclusion,jobs" in args:
            return _cp(
                args, 0, json.dumps({"conclusion": "failure", "jobs": [{"conclusion": "failure", "steps": [{}]}]})
            )
        if args[:2] == ["run", "rerun"]:
            return _cp(args, 0)
        if "status,conclusion" in args:
            return _cp(args, 0, json.dumps({"status": "completed", "conclusion": "success"}))
        return _cp(args, 1)

    mixed = ftr.attempt_transient_recovery(
        "Entering stage: review\nSee https://github.com/Org/Repo/actions/runs/555111\nConnection error.\n",
        worktree=tmp_path,
        retries_used=0,
        gh_runner=mixed_gh,
    )
    assert mixed.should_retry is True
    assert mixed.from_stage == "review"
    assert ["run", "rerun", "555111", "--failed"] in rerun_calls


def test_bounded_retry_cap_and_fail_closed_on_code_test_scope_failures(tmp_path: Path) -> None:
    calls: list[list[str]] = []

    def guard_gh(args: list[str], _cwd: Path) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        if "--log-failed" in args:
            return _cp(args, 0, "FAILED tests/test_core.py::test_x\nAssertionError: 1 != 2\n")
        if "conclusion,jobs" in args:
            return _cp(
                args,
                0,
                json.dumps(
                    {"conclusion": "failure", "jobs": [{"conclusion": "failure", "steps": [{"name": "pytest"}]}]}
                ),
            )
        return _cp(args, 0, "[]")

    exhausted = ftr.attempt_transient_recovery(
        "Entering stage: review\nConnection error.\n",
        worktree=tmp_path,
        retries_used=2,
        retry_cap=2,
        gh_runner=guard_gh,
    )
    assert exhausted.should_retry is False
    assert "exhausted" in exhausted.message

    code_halt = ftr.attempt_transient_recovery(
        "Entering stage: review\n-> Error: resolver pre-push test failed\nConnection error.\n",
        worktree=tmp_path,
        retries_used=0,
        gh_runner=guard_gh,
    )
    assert code_halt.should_retry is False

    scope_fail = ftr.attempt_transient_recovery(
        "Stage 3 refused: the touch set overlaps pull request #10; Connection error.\n",
        worktree=tmp_path,
        retries_used=0,
        gh_runner=guard_gh,
    )
    assert scope_fail.should_retry is False

    execute_fail = ftr.attempt_transient_recovery(
        "Entering stage: execute\nConnection error.\n",
        worktree=tmp_path,
        retries_used=0,
        gh_runner=guard_gh,
    )
    assert execute_fail.should_retry is False

    ci_test_fail = ftr.attempt_transient_recovery(
        "Entering stage: review\n[Review Loop] CI failed at https://github.com/Org/Repo/actions/runs/9001\n",
        worktree=tmp_path,
        retries_used=0,
        gh_runner=guard_gh,
    )
    assert ci_test_fail.should_retry is False
    assert not any(c[:2] == ["run", "rerun"] for c in calls)


def test_run_flow_retries_from_review_up_to_cap_and_stops_when_exhausted(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    intent, worktree = _setup_flow(monkeypatch, tmp_path)
    monkeypatch.setattr(ftr, "_find_failed_run_id", lambda *_a, **_k: None)

    cmds: list[list[str]] = []
    runs = iter(
        [
            (1, "Entering stage: review\nConnection error.\n"),
            (1, "Entering stage: review\nConnection error.\n"),
            (0, ""),
        ]
    )
    monkeypatch.setattr(rhf, "execute_flow_process", lambda cmd, **k: cmds.append(cmd) or next(runs))

    outcome: dict[str, Any] = {}
    rc = rhf.run_flow(intent, worktree, "claude-agent", "claude-opus-5-5", outcome=outcome, transient_retry_cap=2)
    assert rc == 0
    assert len(cmds) == 3
    assert "--from-stage" not in cmds[0]
    assert "--from-stage" in cmds[1] and cmds[1][cmds[1].index("--from-stage") + 1] == "review"
    assert "--from-stage" in cmds[2] and cmds[2][cmds[2].index("--from-stage") + 1] == "review"
    assert outcome["transient_recoveries"] == ["connection_error", "connection_error"]

    cmds_exhausted: list[list[str]] = []
    exhausted_runs = iter(
        [
            (1, "Entering stage: review\nConnection error.\n"),
            (1, "Entering stage: review\nConnection error.\n"),
        ]
    )
    monkeypatch.setattr(
        rhf, "execute_flow_process", lambda cmd, **k: cmds_exhausted.append(cmd) or next(exhausted_runs)
    )
    rc_fail = rhf.run_flow(intent, worktree, "claude-agent", "claude-opus-5-5", transient_retry_cap=1)
    assert rc_fail == 1
    assert len(cmds_exhausted) == 2
