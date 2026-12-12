from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import sys
from collections.abc import Callable, Generator
from typing import Protocol

CAFFEINATE_FLAGS = ("-i", "-s")
MACOS_PLATFORM = "darwin"
RELEASE_WAIT_SECONDS = 5


class PowerHolder(Protocol):
    pid: int

    def terminate(self) -> None: ...

    def wait(self, timeout: float) -> int: ...

    def kill(self) -> None: ...


def power_assertion_command(
    wrapper_pid: int, platform: str | None = None, which: Callable[[str], str | None] = shutil.which
) -> list[str] | None:
    if (platform or sys.platform) != MACOS_PLATFORM:
        return None
    caffeinate = which("caffeinate")
    if caffeinate is None:
        return None
    return [caffeinate, *CAFFEINATE_FLAGS, "-w", str(wrapper_pid)]


def release_power_assertion(holder: PowerHolder) -> None:
    with contextlib.suppress(OSError):
        holder.terminate()
    try:
        holder.wait(timeout=RELEASE_WAIT_SECONDS)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(OSError):
            holder.kill()
    except OSError:
        return


@contextlib.contextmanager
def host_kept_awake(
    log: Callable[[str], None],
    warn: Callable[[str], None],
    platform: str | None = None,
    which: Callable[[str], str | None] = shutil.which,
    popen: Callable[..., PowerHolder] = subprocess.Popen,
    wrapper_pid: int | None = None,
) -> Generator[PowerHolder | None]:
    pid = os.getpid() if wrapper_pid is None else wrapper_pid
    command = power_assertion_command(pid, platform, which)
    if command is None:
        if (platform or sys.platform) == MACOS_PLATFORM:
            warn("caffeinate was not found; the host may sleep and freeze this flow.")
        yield None
        return
    try:
        holder = popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as exc:
        warn(f"Could not hold a host power assertion ({exc}); the host may sleep and freeze this flow.")
        yield None
        return
    log(
        f"Holding a host power assertion until the wrapper exits: "
        f"caffeinate {' '.join(CAFFEINATE_FLAGS)} -w {pid} (caffeinate pid {holder.pid})."
    )
    try:
        yield holder
    finally:
        release_power_assertion(holder)
        log(f"Released the host power assertion (caffeinate pid {holder.pid}).")
