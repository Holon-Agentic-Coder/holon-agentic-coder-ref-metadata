#!/usr/bin/env python3
from __future__ import annotations

import fcntl
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

LOCK_NAME = "harness-commit.lock"
LOCK_TIMEOUT_SECONDS = 300
POLL_SECONDS = 0.2


class HarnessLockTimeout(RuntimeError):
    pass


def lock_path(repo, name=LOCK_NAME):
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return Path(common) / name


@contextmanager
def exclusive_harness_lock(repo, timeout=LOCK_TIMEOUT_SECONDS):
    with exclusive_lock(repo, LOCK_NAME, timeout):
        yield


@contextmanager
def exclusive_lock(repo, name, timeout, on_wait=None):
    with open(lock_path(repo, name), "a") as handle:
        waited = False
        deadline = time.monotonic() + timeout
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise HarnessLockTimeout(f"could not take {name} within {timeout}s") from None
                if on_wait and not waited:
                    on_wait()
                waited = True
                time.sleep(POLL_SECONDS)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)
