from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import TracebackType
from typing import Any

import flow_recovery
from harness_shell import utc_now

MACOS_PLATFORM = "darwin"
BATTERY_WARNING = "host on battery: lid close will sleep the host and stop this flow"
HEARTBEAT_INTERVAL_SECONDS = 60.0
SLEEP_GAP_SECONDS = 300.0
PMSET_TIMEOUT_SECONDS = 15
PMSET_EVENT_RE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} [+-]\d{4})\s+(Sleep|Wake)(?:\s{2,}|\t|$)")
PMSET_TIME_FORMAT = "%Y-%m-%d %H:%M:%S %z"
STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


def is_on_battery(output: str) -> bool:
    return bool(re.search(r"drawing from\s+'?battery power", output, re.IGNORECASE))


def battery_power_warning(
    platform: str | None = None,
    which: Callable[[str], str | None] = shutil.which,
    run_cmd: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> str | None:
    if (platform or sys.platform) != MACOS_PLATFORM:
        return None
    pmset = which("pmset")
    if pmset is None:
        return None
    try:
        done = run_cmd(
            [pmset, "-g", "batt"], capture_output=True, text=True, check=False, timeout=PMSET_TIMEOUT_SECONDS
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0:
        return None
    return BATTERY_WARNING if is_on_battery(done.stdout) else None


def read_pmset_log(
    platform: str | None = None,
    which: Callable[[str], str | None] = shutil.which,
    run_cmd: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> str:
    if (platform or sys.platform) != MACOS_PLATFORM:
        return ""
    pmset = which("pmset")
    if pmset is None:
        return ""
    try:
        done = run_cmd([pmset, "-g", "log"], capture_output=True, text=True, check=False, timeout=PMSET_TIMEOUT_SECONDS)
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout if done.returncode == 0 else ""


def _utc_str(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime(STAMP_FORMAT)


def parse_pmset_sleep_wake(log_text: str, window_start: datetime, window_end: datetime) -> tuple[str, str]:
    low = window_start - timedelta(seconds=60)
    high = window_end + timedelta(seconds=60)
    sleeps: list[datetime] = []
    wakes: list[datetime] = []
    for line in log_text.splitlines():
        match = PMSET_EVENT_RE.match(line)
        if not match:
            continue
        try:
            moment = datetime.strptime(match.group(1), PMSET_TIME_FORMAT).astimezone(UTC)
        except ValueError:
            continue
        if moment < low or moment > high:
            continue
        if match.group(2) == "Sleep":
            sleeps.append(moment)
        else:
            wakes.append(moment)
    sleep_time = sleeps[0] if sleeps else window_start
    wake_time = wakes[-1] if wakes else window_end
    return _utc_str(sleep_time), _utc_str(wake_time)


def current_stage_and_step(steps: Sequence[Mapping[str, Any]], stages: Sequence[str]) -> tuple[str | None, str | None]:
    running = [str(s.get("step")) for s in steps if s.get("status") == "running" and s.get("step")]
    current_step = running[-1] if running else (str(steps[-1].get("step")) if steps and steps[-1].get("step") else None)
    stage_steps = [name.removeprefix("stage:") for name in running if name.startswith("stage:")]
    current_stage = stage_steps[-1] if stage_steps else (stages[-1] if stages else None)
    return current_stage, current_step


def _atomic_merge_json(path: Path, updates: Mapping[str, Any]) -> None:
    if not path.is_file():
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if not isinstance(data, dict):
        return
    data.update(updates)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


class FlowHeartbeat:
    def __init__(
        self,
        state_path: Path,
        slug: str,
        outcome: dict[str, Any],
        worktree: Path | None,
        warn: Callable[[str], None],
        *,
        interval_seconds: float = HEARTBEAT_INTERVAL_SECONDS,
        sleep_gap_seconds: float = SLEEP_GAP_SECONDS,
        wall_clock: Callable[[], datetime] = utc_now,
        pmset_log_reader: Callable[[], str] = read_pmset_log,
    ) -> None:
        self._state_path = state_path
        self._slug = slug
        self._outcome = outcome
        self._worktree = worktree
        self._warn = warn
        self._interval_seconds = interval_seconds
        self._sleep_gap_seconds = sleep_gap_seconds
        self._wall_clock = wall_clock
        self._pmset_log_reader = pmset_log_reader
        self._last_wall = wall_clock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def tick(self) -> None:
        now_wall = self._wall_clock()
        if (now_wall - self._last_wall).total_seconds() > self._sleep_gap_seconds:
            sleep_ts, wake_ts = parse_pmset_sleep_wake(self._pmset_log_reader(), self._last_wall, now_wall)
            self._warn(f"host slept {sleep_ts} -> {wake_ts}")
        self._last_wall = now_wall
        stamp = _utc_str(now_wall)
        step_log = self._outcome.get("step_log")
        steps: list[dict[str, Any]] = list(step_log.steps) if step_log else []
        stages = flow_recovery_stages(self._worktree, self._slug)
        current_stage, current_step = current_stage_and_step(steps, stages)
        updates: dict[str, Any] = {
            "heartbeat_at": stamp,
            "current_stage": current_stage,
            "current_step": current_step,
            "steps": steps,
        }
        if stages:
            updates["completed_stages"] = stages
            updates["stage_reached"] = stages[-1]
        _atomic_merge_json(self._state_path, updates)

    def _loop(self) -> None:
        while not self._stop_event.wait(self._interval_seconds):
            with contextlib.suppress(Exception):  # noqa: BLE001  # why: heartbeat errors must never crash the flow
                self.tick()

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._loop, name=f"heartbeat-{self._slug}", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None

    def __enter__(self) -> FlowHeartbeat:
        self.start()
        return self

    def __exit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc: BaseException | None,
        _tb: TracebackType | None,
    ) -> None:
        self.stop()


def flow_recovery_stages(worktree: Path | None, slug: str) -> list[str]:
    if worktree is None:
        return []
    with contextlib.suppress(OSError, ValueError):
        data = json.loads(flow_recovery.checkpoint_file(worktree, slug).read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("completed_stages"), list):
            return [str(s) for s in data["completed_stages"]]
    return []


def _read_dead_running_state(
    state_dir: Path | None, slug: str, current_pid: int | None, is_dead: Callable[[int], bool]
) -> dict[str, Any] | None:
    if state_dir is None or not slug:
        return None
    path = state_dir / f"flow_{slug}_state.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("status") != "running" or data.get("exit_code") is not None:
        return None
    pid = data.get("pid")
    if not isinstance(pid, int) or pid == (os.getpid() if current_pid is None else current_pid) or not is_dead(pid):
        return None
    return data


def _read_json_dict(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    with contextlib.suppress(OSError, ValueError):
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    return None


def _resolve_heartbeat_at(state_dir: Path | None, slug: str, data: Mapping[str, Any]) -> object:
    if hb := data.get("heartbeat_at"):
        return hb
    candidates: list[Path] = []
    if state_dir is not None and slug:
        candidates.append(state_dir / "flows" / f"{slug}.json")
    raw_wt = data.get("worktree")
    if isinstance(raw_wt, str) and raw_wt.strip():
        wt = Path(raw_wt)
        candidates.append(flow_recovery.run_record_path(wt, slug, state_dir=state_dir))
        candidates.append(flow_recovery.legacy_run_record_path(wt, slug))
    for path in candidates:
        entry = _read_json_dict(path)
        if entry and entry.get("heartbeat_at"):
            return entry["heartbeat_at"]
    return data.get("start_time") or "unknown"


def dead_run_message(
    state_dir: Path | None,
    slug: str,
    current_pid: int | None = None,
    is_dead: Callable[[int], bool] = flow_recovery.is_pid_dead,
) -> str | None:
    data = _read_dead_running_state(state_dir, slug, current_pid, is_dead)
    if data is None:
        return None
    stage = data.get("current_stage") or data.get("stage_reached") or "unknown"
    steps = data.get("steps") or []
    last_step = next(
        (str(s.get("step")) for s in reversed(steps) if isinstance(s, Mapping) and s.get("step")),
        "unknown",
    )
    step = data.get("current_step") or last_step
    last_hb = _resolve_heartbeat_at(state_dir, slug, data)
    return f"previous run died at {stage}/{step} after {last_hb}"


def mark_dead_run_interrupted(worktree: Path | None, slug: str, reason: str = "wrapper_killed") -> None:
    if worktree is None or not slug:
        return
    chk = flow_recovery.checkpoint_file(worktree, slug)
    if not chk.is_file():
        return
    try:
        data = json.loads(chk.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if not isinstance(data, dict) or data.get("current_stage") == "completed" or data.get("status") == "completed":
        return
    if data.get("status") != "interrupted":
        data["status"] = "interrupted"
    data.setdefault("interrupted_reason", reason)
    tmp = chk.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tmp.replace(chk)
