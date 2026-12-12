from __future__ import annotations

import re
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

GH_RETRY_DELAYS_SECONDS = (5.0, 15.0, 45.0)
GH_CALL_TIMEOUT_SECONDS = 120
GH_TIMEOUT_EXIT_CODE = 124
TRANSIENT_GH_FAILURE = re.compile(
    r"HTTP 5\d\d|\b5\d\d (?:Internal Server Error|Bad Gateway|Service Unavailable|Gateway Timeout)"
    r"|timeout|timed out|deadline exceeded",
    re.IGNORECASE,
)


def transient_gh_failure(completed: subprocess.CompletedProcess[str]) -> str | None:
    if completed.returncode == 0:
        return None
    match = TRANSIENT_GH_FAILURE.search(f"{completed.stderr or ''}\n{completed.stdout or ''}")
    return match.group(0) if match else None


def gh_error_tail(completed: subprocess.CompletedProcess[str]) -> str:
    lines = (completed.stderr or "").strip().splitlines()
    return lines[-1] if lines else f"exit {completed.returncode}"


def warn_on_stderr(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def _run_gh_once(command: list[str], cwd: Path) -> tuple[subprocess.CompletedProcess[str], str | None]:
    try:
        completed = subprocess.run(
            command, cwd=cwd, capture_output=True, text=True, check=False, timeout=GH_CALL_TIMEOUT_SECONDS
        )
    except subprocess.TimeoutExpired:
        reason = f"timed out after {GH_CALL_TIMEOUT_SECONDS} s"
        return subprocess.CompletedProcess(command, GH_TIMEOUT_EXIT_CODE, stdout="", stderr=reason), reason
    return completed, transient_gh_failure(completed)


def run_gh_with_retry(
    args: Sequence[str],
    cwd: Path,
    check: bool = False,
    sleep: Callable[[float], None] | None = None,
    warn: Callable[[str], None] = warn_on_stderr,
    delays: Sequence[float] = GH_RETRY_DELAYS_SECONDS,
) -> subprocess.CompletedProcess[str]:
    pause = sleep or time.sleep
    command = ["gh", *args]
    completed, reason = _run_gh_once(command, cwd)
    for retry, delay in enumerate(delays, start=1):
        if reason is None:
            break
        warn(f"gh {' '.join(args[:2])} failed transiently ({reason}); retry {retry}/{len(delays)} in {delay:g} s.")
        pause(delay)
        completed, reason = _run_gh_once(command, cwd)
    if check and completed.returncode != 0:
        raise subprocess.CalledProcessError(completed.returncode, command, completed.stdout, completed.stderr)
    return completed
