from __future__ import annotations

import contextlib
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Generator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import FrameType
from typing import IO, Any

SHUTDOWN_GRACE_SECONDS = 15.0
POLL_INTERVAL_SECONDS = 0.03
DETACHED_ENV = "HOLON_FLOW_DETACHED"


@dataclass(frozen=True)
class ExecutionHooks:
    engine_log: Path | None = None
    on_poll: Callable[[int], bool] | None = None
    on_signal_shutdown: Callable[[int, str], None] | None = None
    grace_seconds: float = SHUTDOWN_GRACE_SECONDS


_ACTIVE_HOOKS: list[ExecutionHooks] = []


@contextlib.contextmanager
def execution_hooks(
    engine_log: Path | None = None,
    on_poll: Callable[[int], bool] | None = None,
    on_signal_shutdown: Callable[[int, str], None] | None = None,
    grace_seconds: float = SHUTDOWN_GRACE_SECONDS,
) -> Generator[None]:
    _ACTIVE_HOOKS.append(ExecutionHooks(engine_log, on_poll, on_signal_shutdown, grace_seconds))
    try:
        yield
    finally:
        _ACTIVE_HOOKS.pop()


def _safe_echo(line: str, broken: list[bool]) -> None:
    if broken[0]:
        return
    try:
        print(line, end="", flush=True)
    except BrokenPipeError:
        broken[0] = True
    except OSError:
        broken[0] = True


def _terminate_child(proc: subprocess.Popen[bytes] | subprocess.Popen[str], grace_seconds: float) -> None:
    if proc.poll() is not None:
        return
    with contextlib.suppress(ProcessLookupError, PermissionError, OSError):
        os.killpg(proc.pid, signal.SIGTERM)
    with contextlib.suppress(ProcessLookupError, PermissionError, OSError):
        proc.terminate()
    deadline = time.monotonic() + grace_seconds
    while proc.poll() is None and time.monotonic() < deadline:
        time.sleep(POLL_INTERVAL_SECONDS)
    if proc.poll() is None:
        with contextlib.suppress(ProcessLookupError, PermissionError, OSError):
            os.killpg(proc.pid, signal.SIGKILL)
        with contextlib.suppress(ProcessLookupError, PermissionError, OSError):
            proc.kill()
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            proc.wait(timeout=5)


def _drain_reader(
    reader: IO[str],
    output_lines: list[str],
    on_line: Callable[[str], None] | None,
    broken: list[bool],
) -> None:
    while True:
        chunk = reader.readline()
        if not chunk:
            break
        _safe_echo(chunk, broken)
        output_lines.append(chunk)
        if on_line is not None:
            on_line(chunk)


def _drain_stream(
    stream: Any,
    output_lines: list[str],
    on_line: Callable[[str], None] | None,
    broken: list[bool],
) -> None:
    for line in stream:
        _safe_echo(line, broken)
        output_lines.append(line)
        if on_line is not None:
            on_line(line)


def _open_engine_log(engine_log: Path | None) -> tuple[Path, bool]:
    if engine_log is not None:
        engine_log.parent.mkdir(parents=True, exist_ok=True)
        return engine_log, False
    with tempfile.NamedTemporaryFile(prefix="holon-flow-engine-", suffix=".log", delete=False) as handle:
        return Path(handle.name), True


def _install_signal_flag(received: list[int]) -> dict[int, Any]:
    previous: dict[int, Any] = {}
    if threading.current_thread() is not threading.main_thread():
        return previous

    def handler(signum: int, _frame: FrameType | None) -> None:
        if not received:
            received.append(signum)

    for sig in (signal.SIGTERM, signal.SIGINT):
        previous[sig] = signal.signal(sig, handler)
    return previous


def _restore_signals(previous: Mapping[int, Any]) -> None:
    for sig, prev in previous.items():
        signal.signal(sig, prev if prev is not None else signal.SIG_DFL)


def _run_tail_loop(
    proc: subprocess.Popen[str],
    reader: IO[str],
    output_lines: list[str],
    on_line: Callable[[str], None] | None,
    broken: list[bool],
    received: list[int],
    on_poll: Callable[[int], bool] | None,
) -> None:
    poll_done = on_poll is None
    next_poll = 0.0
    while proc.poll() is None:
        if received:
            break
        now = time.monotonic()
        if not poll_done and now >= next_poll:
            assert on_poll is not None
            poll_done = on_poll(proc.pid)
            next_poll = now + 1.0
        _drain_reader(reader, output_lines, on_line, broken)
        time.sleep(POLL_INTERVAL_SECONDS)


def _run_child_process(
    cmd: list[str],
    log_path: Path,
    start_offset: int,
    env: dict[str, str] | None,
    output_lines: list[str],
    on_line: Callable[[str], None] | None,
    broken: list[bool],
    received: list[int],
    resolved_poll: Callable[[int], bool] | None,
    resolved_grace: float,
    popen: Callable[..., Any],
) -> int:
    # why: regular-file output prevents SIGPIPE if the wrapper dies; start_new_session lets wrapper manage shutdown.
    with log_path.open("a", encoding="utf-8") as writer:
        proc = popen(cmd, stdout=writer, stderr=subprocess.STDOUT, text=True, start_new_session=True, env=env)
    if getattr(proc, "stdout", None) is not None or not hasattr(proc, "poll"):
        if getattr(proc, "stdout", None) is not None:
            _drain_stream(proc.stdout, output_lines, on_line, broken)
        proc.wait()
        return proc.returncode
    with log_path.open("r", encoding="utf-8", errors="replace") as reader:
        reader.seek(start_offset)
        _run_tail_loop(proc, reader, output_lines, on_line, broken, received, resolved_poll)
        if received:
            _terminate_child(proc, resolved_grace)
        else:
            proc.wait()
        _drain_reader(reader, output_lines, on_line, broken)
    return proc.returncode


def execute_flow_process(
    cmd: list[str],
    dry_run: bool = False,
    env: dict[str, str] | None = None,
    on_line: Callable[[str], None] | None = None,
    engine_log: Path | None = None,
    on_poll: Callable[[int], bool] | None = None,
    on_signal_shutdown: Callable[[int, str], None] | None = None,
    grace_seconds: float | None = None,
    popen: Callable[..., Any] = subprocess.Popen,
) -> tuple[int, str]:
    if dry_run:
        print(f"  [DRY-RUN] {' '.join(cmd)}")
        return 0, ""

    active = _ACTIVE_HOOKS[-1] if _ACTIVE_HOOKS else ExecutionHooks()
    resolved_log = engine_log if engine_log is not None else active.engine_log
    resolved_poll = on_poll if on_poll is not None else active.on_poll
    resolved_shutdown = on_signal_shutdown if on_signal_shutdown is not None else active.on_signal_shutdown
    resolved_grace = grace_seconds if grace_seconds is not None else active.grace_seconds

    log_path, is_temp = _open_engine_log(resolved_log)
    start_offset = log_path.stat().st_size if log_path.is_file() else 0
    output_lines: list[str] = []
    broken = [False]
    received: list[int] = []
    previous_signals = _install_signal_flag(received)
    with contextlib.suppress(BrokenPipeError, OSError):
        print(f"\n\033[1mExecuting command:\033[0m {' '.join(cmd)}\n", flush=True)
    try:
        returncode = _run_child_process(
            cmd,
            log_path,
            start_offset,
            env,
            output_lines,
            on_line,
            broken,
            received,
            resolved_poll,
            resolved_grace,
            popen,
        )
    finally:
        _restore_signals(previous_signals)
        if is_temp and not received:
            with contextlib.suppress(OSError):
                log_path.unlink()

    combined = "".join(output_lines)
    if received:
        signum = received[0]
        if resolved_shutdown is not None:
            resolved_shutdown(signum, combined)
        return 128 + signum, combined
    return returncode, combined


def detach_flow_process(
    script_path: Path,
    raw_argv: Sequence[str],
    log_path: Path,
    *,
    popen: Callable[..., Any] = subprocess.Popen,
    environ: Mapping[str, str] | None = None,
) -> int:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    child_argv = [arg for arg in raw_argv if arg != "--detach"]
    child_env = {**(os.environ if environ is None else environ), DETACHED_ENV: "1"}
    with log_path.open("ab") as log_handle:
        proc = popen(
            [sys.executable, str(script_path), *child_argv],
            stdin=subprocess.DEVNULL,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            env=child_env,
        )
    return int(proc.pid)
