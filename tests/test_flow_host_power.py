import json
import subprocess
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from types import TracebackType
from typing import Never

import host_power
import host_sleep
import pytest
import run_holon_flow as rhf

SHORTEST_FLOW_WAIT_SECONDS = 1
CONFIG_LOAD_REFUSAL = (
    "[2026-12-08T10:59:56Z] Stage 3 refused: the whole-tree ratchets config could not be loaded: "
    "holon-config/hygiene/whole_tree_ratchets.json field 'ratchet_paths' must be a list of non-empty strings; "
    "fix the config, or rerun with --allow-overlap.\n"
)
OVERLAP_REFUSAL = (
    "[2026-11-18T06:22:15Z] Stage 3 refused: the touch set overlaps pull request #205 on flow/x.py; wait for it to "
    "merge, or rerun with --allow-overlap\n"
)


class FakeCaffeinate:
    pid = 4242

    def __init__(self, hangs_on_terminate: bool = False) -> None:
        self.events: list[str] = []
        self.hangs_on_terminate = hangs_on_terminate

    def terminate(self) -> None:
        self.events.append("terminate")

    def wait(self, timeout: float) -> int:
        self.events.append("wait")
        if self.hangs_on_terminate and "kill" not in self.events:
            raise subprocess.TimeoutExpired("caffeinate", timeout)
        return 0

    def kill(self) -> None:
        self.events.append("kill")


def _hold(
    platform: str,
    which: Callable[[str], str | None],
    holder: FakeCaffeinate | None = None,
    popen: Callable[..., FakeCaffeinate] | None = None,
) -> tuple[list[list[str]], list[str], list[str], host_power.PowerHolder | None, list[str] | None]:
    launched: list[list[str]] = []
    info: list[str] = []
    warnings: list[str] = []

    def fake_popen(command: list[str], **kwargs: object) -> FakeCaffeinate:
        launched.append(command)
        assert holder is not None
        return holder

    with host_power.host_kept_awake(
        info.append, warnings.append, platform=platform, which=which, popen=popen or fake_popen, wrapper_pid=777
    ) as held:
        inside = list(holder.events) if holder else None
    return launched, info, warnings, held, inside


def test_macos_holds_caffeinate_bound_to_the_wrapper_pid_and_releases_it_on_exit() -> None:
    holder = FakeCaffeinate()
    launched, info, warnings, held, inside = _hold("darwin", lambda name: f"/usr/bin/{name}", holder)
    assert launched == [["/usr/bin/caffeinate", "-i", "-s", "-w", "777"]]
    assert held is holder and inside == []
    assert holder.events == ["terminate", "wait"]
    assert "caffeinate -i -s -w 777" in info[0] and "4242" in info[0]
    assert "Released the host power assertion" in info[1]
    assert warnings == []


def test_the_assertion_is_released_when_the_run_raises() -> None:
    holder = FakeCaffeinate()
    with (
        pytest.raises(KeyboardInterrupt),
        host_power.host_kept_awake(
            lambda m: None, lambda m: None, platform="darwin", which=lambda n: n, popen=lambda c, **k: holder
        ),
    ):
        raise KeyboardInterrupt
    assert holder.events == ["terminate", "wait"]


def test_a_caffeinate_that_ignores_terminate_is_killed() -> None:
    holder = FakeCaffeinate(hangs_on_terminate=True)
    _hold("darwin", lambda name: name, holder)
    assert holder.events == ["terminate", "wait", "kill"]


@pytest.mark.parametrize("platform", ["linux", "win32"])
def test_other_platforms_start_nothing_and_log_nothing(platform: str) -> None:
    launched, info, warnings, held, _ = _hold(platform, lambda name: f"/usr/bin/{name}")
    assert (launched, info, warnings, held) == ([], [], [], None)


def test_macos_without_caffeinate_warns_and_runs_on() -> None:
    launched, info, warnings, held, _ = _hold("darwin", lambda name: None)
    assert launched == [] and held is None and info == []
    assert "caffeinate was not found" in warnings[0]


def test_a_caffeinate_that_cannot_start_warns_and_runs_on() -> None:
    def refusing_popen(command: list[str], **kwargs: object) -> Never:
        raise OSError("no exec")

    launched, info, warnings, held, _ = _hold("darwin", lambda name: name, popen=refusing_popen)
    assert held is None and info == [] and "no exec" in warnings[0]


def _main_with_recorded_hold(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, extra_argv: list[str]) -> list[str]:
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g"}))
    worktree = tmp_path / "flow-demo"
    (worktree / ".git").mkdir(parents=True)
    events: list[str] = []

    class RecordedHold:
        def __enter__(self) -> None:
            events.append("held")

        def __exit__(
            self,
            exc_type: type[BaseException] | None,
            exc: BaseException | None,
            traceback: TracebackType | None,
        ) -> None:
            events.append("released")

    def fake_engine(cmd: list[str], **kwargs: object) -> tuple[int, str]:
        events.append("engine")
        return 0, ""

    def fake_notify(*args: object) -> None:
        events.append("notified")

    monkeypatch.setattr(rhf, "host_kept_awake", lambda log, warn: RecordedHold())
    monkeypatch.setenv(rhf.LOG_DIR_ENV, str(tmp_path / "todo"))
    monkeypatch.setattr(rhf, "STATE_DIR", tmp_path / ".subagent")
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(rhf, "execute_flow_process", fake_engine)
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": [], "pr": None})
    monkeypatch.setattr(rhf, "_notify_outcome", fake_notify)
    monkeypatch.setattr(
        sys, "argv", ["run_holon_flow.py", str(intent), "--target-worktree", str(worktree), *extra_argv]
    )
    with pytest.raises(SystemExit):
        rhf.main()
    return events


def test_the_wrapper_holds_the_assertion_around_the_whole_run(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    assert _main_with_recorded_hold(monkeypatch, tmp_path, []) == ["held", "engine", "notified", "released"]


def test_a_resume_holds_the_assertion_too(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    events = _main_with_recorded_hold(monkeypatch, tmp_path, ["--from-stage", "review"])
    assert events[0] == "held" and events[-1] == "released"


def test_a_dry_run_holds_no_assertion(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    assert "held" not in _main_with_recorded_hold(monkeypatch, tmp_path, ["--dry-run"])


class SteppedClock:
    def __init__(self, readings: list[float]) -> None:
        self.readings = list(readings)

    def __call__(self) -> float:
        return self.readings.pop(0)


def test_a_step_end_records_wall_time_next_to_monotonic_time(capsys: pytest.CaptureFixture[str]) -> None:
    steps = rhf.StepLog(monotonic_clock=SteppedClock([100.0, 112.5]), wall_clock=SteppedClock([5000.0, 5013.0]))
    steps.start("verify")
    steps.end("verify")
    out = capsys.readouterr().out
    assert "step end: verify (ok, 12.5 s, wall 13.0 s)" in out
    assert "host suspended" not in out
    assert (steps.steps[0]["elapsed_seconds"], steps.steps[0]["wall_seconds"]) == (12.5, 13.0)


def test_wall_time_running_ahead_of_monotonic_time_warns_of_a_host_suspend(capsys: pytest.CaptureFixture[str]) -> None:
    steps = rhf.StepLog(monotonic_clock=SteppedClock([0.0, 1505.1]), wall_clock=SteppedClock([0.0, 4561.0]))
    steps.start("stage:execute")
    steps.end("stage:execute", "success")
    out = capsys.readouterr().out
    assert "step end: stage:execute (success, 1505.1 s, wall 4561.0 s)" in out
    assert "WARN: host suspended ~3056 s during stage:execute" in out


def test_drift_at_the_threshold_does_not_warn(capsys: pytest.CaptureFixture[str]) -> None:
    steps = rhf.StepLog(monotonic_clock=SteppedClock([0.0, 10.0]), wall_clock=SteppedClock([0.0, 40.0]))
    steps.start("verify")
    steps.end("verify")
    assert "host suspended" not in capsys.readouterr().out
    steps = rhf.StepLog(monotonic_clock=SteppedClock([0.0, 10.0]), wall_clock=SteppedClock([0.0, 40.5]))
    steps.start("verify")
    steps.end("verify")
    assert "host suspended ~30 s during verify" in capsys.readouterr().out


def _refused_run(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, refusal: str) -> tuple[int, list[list[str]]]:
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g", "description": "d"}))
    worktree = tmp_path / "flow-demo"
    (worktree / ".git").mkdir(parents=True)
    launched: list[list[str]] = []

    def fake_engine(cmd: list[str], **kwargs: object) -> tuple[int, str]:
        launched.append(cmd)
        return 1, refusal

    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(rhf, "execute_flow_process", fake_engine)
    real_sleep = rhf.time.sleep

    def refuse_flow_wait(seconds: float) -> None:
        # why: subprocess polls its child with millisecond sleeps through the same time.sleep
        if seconds >= SHORTEST_FLOW_WAIT_SECONDS:
            pytest.fail("a non-overlap refusal must not be waited out")
        real_sleep(seconds)

    monkeypatch.setattr(rhf.time, "sleep", refuse_flow_wait)
    code = rhf.run_flow(intent, worktree, "claude-agent", "claude-sonnet-5-5")
    return code, launched


def test_a_config_load_refusal_is_not_labelled_a_touch_set_overlap(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, launched = _refused_run(monkeypatch, tmp_path, CONFIG_LOAD_REFUSAL)
    captured = capsys.readouterr()
    assert code == 1 and len(launched) == 1
    assert "refused for a touch-set overlap" not in captured.err
    assert "not for a touch-set overlap" in captured.err
    assert "the whole-tree ratchets config could not be loaded" in captured.out


def test_a_config_load_refusal_does_not_park_the_flow_as_an_overlap(tmp_path: Path) -> None:
    state = rhf.build_flow_state("demo", 1, {"output": CONFIG_LOAD_REFUSAL}, tmp_path)
    assert state["status"] == "failed" and "overlap" not in state["next_action"]


def test_a_touch_set_overlap_refusal_keeps_its_overlap_label() -> None:
    assert "refused for a touch-set overlap" in rhf.admission_refusal_message(OVERLAP_REFUSAL)
    assert "refused for a touch-set overlap" not in rhf.admission_refusal_message(CONFIG_LOAD_REFUSAL)


def test_0862_battery_warning_logged_on_battery_and_none_on_ac() -> None:
    batt_out = "Now drawing from 'Battery Power'\n -InternalBattery-0 70%; discharging\n"
    ac_out = "Now drawing from 'AC Power'\n -InternalBattery-0 100%; charged\n"

    def run_batt(cmd: list[str], **_k: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 0, stdout=batt_out, stderr="")

    def run_ac(cmd: list[str], **_k: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 0, stdout=ac_out, stderr="")

    assert (
        host_sleep.battery_power_warning(platform="darwin", which=lambda n: "/usr/bin/pmset", run_cmd=run_batt)
        == host_sleep.BATTERY_WARNING
    )
    assert host_sleep.battery_power_warning(platform="darwin", which=lambda n: "/usr/bin/pmset", run_cmd=run_ac) is None
    assert (
        host_sleep.battery_power_warning(platform="linux", which=lambda n: "/usr/bin/pmset", run_cmd=run_batt) is None
    )


def test_0862_heartbeat_detects_five_minute_gap_and_logs_pmset_sleep_wake(tmp_path: Path) -> None:
    state_path = tmp_path / "flow_demo_state.json"
    state_path.write_text(json.dumps({"slug": "demo", "status": "running"}), encoding="utf-8")
    steps = rhf.StepLog()
    steps.start("stage:execute")
    outcome: dict[str, object] = {"step_log": steps}
    times = iter(
        [
            datetime(2026, 12, 9, 6, 0, 0, tzinfo=UTC),
            datetime(2026, 12, 9, 6, 1, 0, tzinfo=UTC),
            datetime(2026, 12, 9, 11, 0, 10, tzinfo=UTC),
        ]
    )
    pmset_log = (
        "2026-12-09 17:05:12 +1100 Sleep               \tEntering Sleep state due to 'Clamshell Sleep'\n"
        "2026-12-09 17:05:15 +1100 Wake Requests       \tignored request\n"
        "2026-12-09 22:00:05 +1100 Wake                \tWake from Deep Idle\n"
    )
    warnings: list[str] = []
    hb = host_sleep.FlowHeartbeat(
        state_path,
        "demo",
        outcome,
        None,
        warnings.append,
        wall_clock=lambda: next(times),
        pmset_log_reader=lambda: pmset_log,
    )
    hb.tick()
    assert warnings == []
    hb.tick()
    assert warnings == ["host slept 2026-12-09T06:05:12Z -> 2026-12-09T11:00:05Z"]
    saved = json.loads(state_path.read_text(encoding="utf-8"))
    assert saved["heartbeat_at"] == "2026-12-09T11:00:10Z"
    assert saved["current_stage"] == "execute"
    assert saved["current_step"] == "stage:execute"


def test_0862_resume_logs_dead_run_stage_step_and_last_heartbeat(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_dir = tmp_path / ".subagent"
    state_dir.mkdir()
    (state_dir / "flow_demo_state.json").write_text(
        json.dumps(
            {
                "slug": "demo",
                "status": "running",
                "exit_code": None,
                "pid": 999999,
                "heartbeat_at": "2026-12-09T06:04:00Z",
                "current_stage": "execute",
                "current_step": "stage:execute",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(host_sleep.flow_recovery, "is_pid_dead", lambda pid: pid == 999999)
    monkeypatch.setattr(rhf, "battery_power_warning", lambda: host_sleep.BATTERY_WARNING)
    _main_with_recorded_hold(monkeypatch, tmp_path, ["--from-stage", "execute"])
    out = capsys.readouterr().out
    assert host_sleep.BATTERY_WARNING in out
    assert "previous run died at execute/stage:execute after 2026-12-09T06:04:00Z" in out


def test_heartbeat_tick_does_not_create_or_modify_worktree_run_record(tmp_path: Path) -> None:
    worktree = tmp_path / "flow-demo"
    (worktree / ".holon" / "flow").mkdir(parents=True)
    state_path = tmp_path / ".subagent" / "flow_demo_state.json"
    state_path.parent.mkdir(parents=True)
    state_path.write_text(json.dumps({"slug": "demo", "status": "running"}), encoding="utf-8")

    steps = rhf.StepLog()
    steps.start("stage:execute")
    outcome: dict[str, object] = {"step_log": steps}
    times = iter(
        [
            datetime(2026, 12, 13, 18, 0, 0, tzinfo=UTC),
            datetime(2026, 12, 13, 18, 1, 0, tzinfo=UTC),
            datetime(2026, 12, 13, 18, 2, 0, tzinfo=UTC),
        ]
    )
    hb = host_sleep.FlowHeartbeat(
        state_path,
        "demo",
        outcome,
        worktree,
        lambda _msg: None,
        wall_clock=lambda: next(times),
        pmset_log_reader=lambda: "",
    )
    hb.tick()
    legacy_run = host_sleep.flow_recovery.legacy_run_record_path(worktree, "demo")
    assert not legacy_run.exists()
    saved = json.loads(state_path.read_text(encoding="utf-8"))
    assert saved["heartbeat_at"] == "2026-12-13T18:01:00Z"

    legacy_run.write_text(json.dumps({"pid": 123, "run_id": "r1", "slug": "demo"}), encoding="utf-8")
    before_bytes = legacy_run.read_bytes()
    before_stat = legacy_run.stat()
    hb.tick()
    assert legacy_run.read_bytes() == before_bytes
    assert legacy_run.stat().st_mtime_ns == before_stat.st_mtime_ns
    assert json.loads(state_path.read_text(encoding="utf-8"))["heartbeat_at"] == "2026-12-13T18:02:00Z"


def test_dead_run_message_falls_back_to_legacy_run_record_when_state_lacks_heartbeat(tmp_path: Path) -> None:
    state_dir = tmp_path / ".subagent"
    state_dir.mkdir()
    wt = tmp_path / "flow-demo"
    legacy = host_sleep.flow_recovery.legacy_run_record_path(wt, "demo")
    legacy.parent.mkdir(parents=True)
    legacy.write_text(json.dumps({"heartbeat_at": "2026-12-13T17:00:00Z"}), encoding="utf-8")
    (state_dir / "flow_demo_state.json").write_text(
        json.dumps(
            {
                "slug": "demo",
                "status": "running",
                "exit_code": None,
                "pid": 999999,
                "worktree": str(wt),
                "current_stage": "execute",
                "current_step": "stage:execute",
            }
        ),
        encoding="utf-8",
    )
    msg = host_sleep.dead_run_message(state_dir, "demo", is_dead=lambda pid: pid == 999999)
    assert msg == "previous run died at execute/stage:execute after 2026-12-13T17:00:00Z"
