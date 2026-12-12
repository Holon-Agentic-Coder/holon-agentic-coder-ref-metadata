#!/usr/bin/env python3
from __future__ import annotations

import fcntl
import subprocess
import time
from collections.abc import Callable, Generator
from contextlib import contextmanager
from pathlib import Path

LOCK_NAME = "harness-commit.lock"
RUNNER_IMAGE_LOCK = Path.home() / ".holon" / "locks" / "runner-image-rebuild.lock"
RUNNER_IMAGE_LOCK_HELD_ENV = "HOLON_RUNNER_IMAGE_LOCK_HELD"
LOCK_TIMEOUT_SECONDS = 300
POLL_SECONDS = 0.2


class HarnessLockTimeout(RuntimeError):
    pass


def lock_path(repo: Path | str, name: str = LOCK_NAME) -> Path:
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return Path(common) / name


@contextmanager
def exclusive_harness_lock(repo: Path | str, timeout: float = LOCK_TIMEOUT_SECONDS) -> Generator[None]:
    with exclusive_lock(repo, LOCK_NAME, timeout):
        yield


@contextmanager
def exclusive_lock(
    repo: Path | str, name: str, timeout: float, on_wait: Callable[[], object] | None = None
) -> Generator[None]:
    with exclusive_file_lock(lock_path(repo, name), timeout, on_wait):
        yield


@contextmanager
def exclusive_file_lock(
    path: Path | str, timeout: float, on_wait: Callable[[], object] | None = None
) -> Generator[None]:
    with open(path, "a") as handle:
        waited = False
        deadline = time.monotonic() + timeout
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise HarnessLockTimeout(f"could not take {Path(path).name} within {timeout}s") from None
                if on_wait and not waited:
                    on_wait()
                waited = True
                time.sleep(POLL_SECONDS)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)
