from __future__ import annotations

import contextlib
import json
import re
import subprocess
import time
from collections.abc import Callable, Generator
from pathlib import Path

DOCKER_WAIT_TIMEOUT_SECONDS = 300.0
DOCKER_POLL_SECONDS = 15.0
DOCKER_PROBE_TIMEOUT_SECONDS = 30
DOCKER_STAGES = ("intent", "plan", "execute", "review", "calibrate")
DOCKER_DOWN_RE = re.compile(
    r"cannot\s+connect\s+to\s+the\s+docker\s+daemon"
    r"|is\s+the\s+docker\s+daemon\s+running"
    r"|docker\s+daemon\s+is\s+not\s+running"
    r"|error\s+during\s+connect[^\n]*docker"
    r"|docker\.sock[^\n]*(?:no\s+such\s+file|connection\s+refused)",
    re.IGNORECASE,
)

_STAGE_STACK: list[str | None] = []


@contextlib.contextmanager
def docker_stage_context(stage: str | None) -> Generator[None]:
    _STAGE_STACK.append(stage)
    try:
        yield
    finally:
        _STAGE_STACK.pop()


def active_docker_stage() -> str | None:
    return _STAGE_STACK[-1] if _STAGE_STACK else None


def stage_needs_docker(stage: str | None) -> bool:
    if stage is None:
        return True
    return stage.strip().lower() != "completed"


def _stage_from_checkpoint_data(data: dict[str, object]) -> str:
    current = str(data.get("current_stage") or "").strip().lower()
    if current in DOCKER_STAGES or current == "completed":
        return current
    raw_done = data.get("completed_stages")
    done = {str(s).strip().lower() for s in raw_done} if isinstance(raw_done, list) else set()
    return next((stage for stage in DOCKER_STAGES if stage not in done), "calibrate")


def resolve_flow_stage(
    target_worktree: Path,
    slug: str | None,
    from_stage: str | None,
    checkpoint: Path | None,
) -> str:
    if from_stage:
        return from_stage.strip().lower()
    chk = checkpoint
    if chk is None and slug:
        candidate = target_worktree / ".holon" / "flow" / f"checkpoint-{slug}.json"
        if candidate.is_file():
            chk = candidate
    if chk is None or not chk.is_file():
        return "intent"
    with contextlib.suppress(OSError, ValueError):
        data = json.loads(chk.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return _stage_from_checkpoint_data(data)
    return "intent"


def is_docker_daemon_error(output: str) -> bool:
    if not output:
        return False
    tail = "\n".join(output.splitlines()[-80:])
    return bool(DOCKER_DOWN_RE.search(tail) or DOCKER_DOWN_RE.search(output))


def docker_daemon_ready(
    run_cmd: Callable[..., subprocess.CompletedProcess[str]] | None = None,
) -> tuple[bool, str]:
    runner = run_cmd or subprocess.run
    try:
        res = runner(
            ["docker", "info"],
            capture_output=True,
            text=True,
            check=False,
            timeout=DOCKER_PROBE_TIMEOUT_SECONDS,
        )
    except FileNotFoundError:
        raise
    except (OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)
    if res.returncode == 0:
        return True, ""
    detail = (res.stderr or res.stdout or "").strip().splitlines()
    return False, detail[-1] if detail else f"docker info exited {res.returncode}"


def wait_for_docker_daemon(
    stage: str | None = None,
    *,
    timeout: float = DOCKER_WAIT_TIMEOUT_SECONDS,
    poll: float = DOCKER_POLL_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    log: Callable[[str], None] = print,
    warn: Callable[[str], None] = print,
    probe: Callable[[], tuple[bool, str]] | None = None,
) -> tuple[bool, str | None]:
    if not stage_needs_docker(stage):
        return True, None
    check = probe or docker_daemon_ready
    ready, detail = check()
    if ready:
        return True, None
    stage_label = stage or "intent"
    started = clock()
    deadline = started + max(0.0, timeout)
    warn(
        f"Docker daemon is not running before stage '{stage_label}' ({detail}); "
        f"waiting up to {int(timeout)} s (polling every {int(poll)} s)."
    )
    while True:
        remaining = deadline - clock()
        if remaining <= 0:
            break
        step = min(poll, remaining) if poll > 0 else remaining
        sleep(step)
        ready, detail = check()
        if ready:
            waited = max(0, int(clock() - started))
            log(f"Docker daemon is running again after {waited} s (stage '{stage_label}').")
            return True, None
    return False, (
        f"Docker daemon is not running after waiting {int(timeout)} s before stage '{stage_label}' ({detail}). "
        f"Start Docker and resume from stage '{stage_label}' (--from-stage {stage_label} or --checkpoint)."
    )
