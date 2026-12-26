#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import json
import math
import os
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import time
import uuid
from collections.abc import Callable, Generator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import FrameType
from typing import TextIO

import test_guard
from harness_shell import run_captured, without_git_guard

SLOTS_ENV = "HOLON_TEST_SLOTS"
WAIT_ENV = "HOLON_TEST_SLOT_WAIT_SECONDS"
DEFAULT_SLOTS = 2
DEFAULT_WAIT_SECONDS = 3600.0
DEFAULT_RUN_TIMEOUT_SECONDS = 3600.0
POLL_SECONDS = 2.0
LEASE_GRACE_SECONDS = 60.0
KILL_GRACE_SECONDS = 10.0
SLOT_DIR_NAME = "holon-test-slots"
OWNER_FILE = "owner.json"
STEP = "tests:slot-wait"
TIMED_OUT = "timeout, ran without a slot"
UNAVAILABLE = "slot dir unavailable, ran without a slot"
RUN_TIMEOUT_EXIT = 124
FORWARDED_SIGNALS = (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)


def pid_is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except (ProcessLookupError, OverflowError):
        return False
    except PermissionError:
        return True
    return True


def configured_count() -> int:
    try:
        return int(os.environ.get(SLOTS_ENV, str(DEFAULT_SLOTS)))
    except ValueError:
        return DEFAULT_SLOTS


def configured_wait_seconds() -> float:
    try:
        value = float(os.environ.get(WAIT_ENV, str(DEFAULT_WAIT_SECONDS)))
    except ValueError:
        return DEFAULT_WAIT_SECONDS
    return value if math.isfinite(value) and value >= 0 else DEFAULT_WAIT_SECONDS


@dataclass(frozen=True)
class SlotSettings:
    count: int = DEFAULT_SLOTS
    wait_seconds: float = DEFAULT_WAIT_SECONDS
    poll_seconds: float = POLL_SECONDS
    clock: Callable[[], float] = time.time
    sleep: Callable[[float], None] = time.sleep
    hostname: str = field(default_factory=socket.gethostname)
    pid: int = field(default_factory=os.getpid)
    pid_alive: Callable[[int], bool] = pid_is_alive
    stream: TextIO | None = None

    @classmethod
    def from_environment(cls) -> SlotSettings:
        return cls(count=configured_count(), wait_seconds=configured_wait_seconds())


@dataclass(frozen=True)
class Lease:
    settings: SlotSettings
    token: str
    lease_seconds: float

    def owner_record(self, pid: int) -> dict[str, object]:
        now = self.settings.clock()
        return {
            "pid": pid,
            "hostname": self.settings.hostname,
            "token": self.token,
            "acquired_at": now,
            "expires_at": now + self.lease_seconds,
        }


@dataclass(frozen=True)
class Holder:
    device: int
    inode: int
    mtime: float
    owner: dict[str, object] | None

    @property
    def token(self) -> object:
        return None if self.owner is None else self.owner.get("token")

    def same_as(self, other: Holder | None) -> bool:
        return other is not None and (self.device, self.inode, self.token) == (other.device, other.inode, other.token)


def slot_root(workspace: Path) -> Path | None:
    try:
        done = run_captured(
            ["git", "-C", str(workspace), "rev-parse", "--path-format=absolute", "--git-common-dir"], timeout=30
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    common_dir = Path(done.stdout.strip())
    if done.returncode != 0 or not done.stdout.strip() or not common_dir.is_dir():
        return None
    root = common_dir / SLOT_DIR_NAME
    try:
        root.mkdir(exist_ok=True)
    except OSError:
        return None
    return root


def write_owner(slot: Path, owner: dict[str, object]) -> None:
    staging = slot / f".{OWNER_FILE}.{owner['token']}"
    staging.write_text(json.dumps(owner), encoding="utf-8")
    os.replace(staging, slot / OWNER_FILE)


def read_owner(slot: Path) -> dict[str, object] | None:
    try:
        owner = json.loads((slot / OWNER_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return owner if isinstance(owner, dict) else None


def holder_of(slot: Path) -> Holder | None:
    try:
        info = slot.stat()
    except OSError:
        return None
    return Holder(info.st_dev, info.st_ino, info.st_mtime, read_owner(slot))


def lease_terms(owner: dict[str, object] | None) -> tuple[float, int] | None:
    if owner is None:
        return None
    expires_at, pid = owner.get("expires_at"), owner.get("pid")
    if isinstance(expires_at, bool) or not isinstance(expires_at, int | float):
        return None
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        return None
    return float(expires_at), pid


def is_stale(holder: Holder, settings: SlotSettings, now: float) -> bool:
    terms = lease_terms(holder.owner)
    if holder.owner is None or terms is None:
        return now - holder.mtime > LEASE_GRACE_SECONDS
    expires_at, pid = terms
    if expires_at < now:
        return True
    return holder.owner.get("hostname") == settings.hostname and not settings.pid_alive(pid)


def discard(slot: Path, judged: Holder) -> bool:
    # why: rename first so only one of several racing reclaimers or releasers removes the slot
    doomed = slot.parent / f"reclaimed-{uuid.uuid4().hex}"
    try:
        os.rename(slot, doomed)
    except OSError:
        return False
    if judged.same_as(holder_of(doomed)):
        shutil.rmtree(doomed, ignore_errors=True)
        return True
    # why: hand back a slot re-taken after it was judged, so a lease this process does not own is never removed
    with contextlib.suppress(OSError):
        os.rename(doomed, slot)
    return False


def try_take(slot: Path, lease: Lease) -> Path | None:
    try:
        slot.mkdir()
    except FileExistsError:
        return None
    try:
        write_owner(slot, lease.owner_record(lease.settings.pid))
    except OSError:
        shutil.rmtree(slot, ignore_errors=True)
        raise
    return slot


def first_free_slot(root: Path, lease: Lease) -> Path | None:
    settings = lease.settings
    for index in range(settings.count):
        path = root / f"slot-{index}"
        slot = try_take(path, lease)
        holder = holder_of(path) if slot is None else None
        if holder is not None and is_stale(holder, settings, settings.clock()):
            discard(path, holder)
            slot = try_take(path, lease)
        if slot is not None:
            return slot
    return None


def acquire(root: Path, lease: Lease) -> Path | None:
    settings = lease.settings
    deadline = settings.clock() + settings.wait_seconds
    while True:
        slot = first_free_slot(root, lease)
        if slot is not None or settings.clock() >= deadline:
            return slot
        settings.sleep(settings.poll_seconds)


def release(slot: Path, token: str) -> bool:
    holder = holder_of(slot)
    return holder is not None and holder.token == token and discard(slot, holder)


def report(settings: SlotSettings, line: str) -> None:
    with contextlib.suppress(OSError, ValueError):
        print(line, file=settings.stream or sys.stderr, flush=True)


def wait_for_slot(workspace: Path, lease: Lease) -> Path | None:
    settings = lease.settings
    started = settings.clock()
    report(settings, f"step start: {STEP}")
    root = slot_root(workspace)
    slot: Path | None = None
    outcome = UNAVAILABLE
    if root is not None:
        with contextlib.suppress(OSError):
            slot = acquire(root, lease)
            outcome = slot.name if slot is not None else TIMED_OUT
    report(settings, f"step end: {STEP} ({outcome}, {round(settings.clock() - started)} s)")
    return slot


@dataclass(frozen=True)
class HeldSlot:
    lease: Lease
    slot: Path | None

    def hand_over(self, pid: int) -> None:
        if self.slot is None:
            return
        holder = holder_of(self.slot)
        if holder is not None and holder.token == self.lease.token:
            write_owner(self.slot, self.lease.owner_record(pid))


@contextlib.contextmanager
def suite_slot(workspace: Path, timeout_seconds: float, settings: SlotSettings | None = None) -> Generator[HeldSlot]:
    chosen = settings or SlotSettings.from_environment()
    lease = Lease(chosen, uuid.uuid4().hex, timeout_seconds + LEASE_GRACE_SECONDS)
    slot = wait_for_slot(workspace, lease) if chosen.count > 0 else None
    try:
        yield HeldSlot(lease, slot)
    finally:
        if slot is not None:
            release(slot, lease.token)


class Interrupted(Exception):
    def __init__(self, signum: int) -> None:
        super().__init__(signum)
        self.signum = signum


def raise_interrupted(signum: int, _frame: FrameType | None) -> None:
    raise Interrupted(signum)


def stop_group(child: subprocess.Popen[bytes]) -> None:
    for signum, wait_seconds in ((signal.SIGTERM, KILL_GRACE_SECONDS), (signal.SIGKILL, None)):
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(child.pid, signum)
        with contextlib.suppress(subprocess.TimeoutExpired):
            child.wait(wait_seconds)
            return


def run_command(
    command: Sequence[str], timeout_seconds: float, on_start: Callable[[int], None], cwd: Path | None = None
) -> int:
    previous = {signum: signal.signal(signum, raise_interrupted) for signum in FORWARDED_SIGNALS}
    # why: its own session lets a timeout or an interrupt stop the whole suite, pytest-xdist workers included
    child = subprocess.Popen(list(command), start_new_session=True, cwd=cwd, env=without_git_guard(os.environ))
    try:
        on_start(child.pid)
        return child.wait(timeout_seconds)
    except subprocess.TimeoutExpired:
        print(f"suite_lock: {shlex.join(command)} ran past {timeout_seconds:g} s; stopped it", file=sys.stderr)
        return RUN_TIMEOUT_EXIT
    except Interrupted as interrupted:
        return 128 + interrupted.signum
    finally:
        if child.poll() is None:
            stop_group(child)
        for signum, handler in previous.items():
            signal.signal(signum, handler)


def run_locked(
    command: Sequence[str], workspace: Path, timeout_seconds: float, settings: SlotSettings | None = None
) -> int:
    with suite_slot(workspace, timeout_seconds, settings) as held:
        # why: the suite outlives a SIGKILLed lock holder, so the lease names the suite's pid for the liveness check
        return run_command(command, timeout_seconds, held.hand_over, cwd=workspace)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Host-wide full-suite lease shared with the engine's HOLON_TEST_SLOTS")
    commands = parser.add_subparsers(dest="action", required=True)
    run = commands.add_parser("run", help="Run a command holding one full-suite slot of the workspace's repository")
    run.add_argument("--workspace", type=Path, default=Path.cwd())
    run.add_argument("--timeout", type=float, default=DEFAULT_RUN_TIMEOUT_SECONDS)
    run.add_argument("command", nargs=argparse.REMAINDER)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    problem = test_guard.refusal(command, str(args.workspace.resolve())) if command else "run needs a command after --"
    if problem:
        parser.error(problem)
    return run_locked(command, args.workspace, args.timeout)


if __name__ == "__main__":
    sys.exit(main())
