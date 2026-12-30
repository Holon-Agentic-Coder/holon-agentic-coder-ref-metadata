#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

import harness_bootstrap  # noqa: F401
import engine_in_use
import harness_lock
from harness_shell import git

REMOTE_MAIN = "refs/remotes/origin/main"
FETCH_REFSPEC = f"+refs/heads/main:{REMOTE_MAIN}"
FETCH_ATTEMPTS = 5
MERGE_ATTEMPTS = 2
RETRY_SECONDS = 2.0
IN_USE_EXIT = 4
TARGETS = ("holon-agentic-coder", "holon-coherence")
LOCK_CONTENTION = (
    "cannot lock ref",
    ".lock': file exists",
    "unable to create",
    "unable to update local ref",
    "another git process seems to be running",
)


class SyncError(RuntimeError):
    exit_code = 1


class EngineInUse(SyncError):
    exit_code = IN_USE_EXIT


def is_lock_contention(output: str) -> bool:
    lowered = output.lower()
    return any(marker in lowered for marker in LOCK_CONTENTION)


def fetch_main(
    repo: Path | str,
    attempts: int = FETCH_ATTEMPTS,
    delay: float = RETRY_SECONDS,
    sleep: Callable[[float], object] = time.sleep,
) -> None:
    for attempt in range(1, attempts + 1):
        done = git(repo, "fetch", "--no-write-fetch-head", "origin", FETCH_REFSPEC)
        if done.returncode == 0:
            return
        output = done.stderr + done.stdout
        if attempt == attempts or not is_lock_contention(output):
            raise SyncError(f"git fetch origin main failed: {output.strip()}")
        sleep(delay * attempt)


def fast_forward(
    repo: Path | str,
    attempts: int = MERGE_ATTEMPTS,
    delay: float = RETRY_SECONDS,
    sleep: Callable[[float], object] = time.sleep,
) -> None:
    for attempt in range(1, attempts + 1):
        done = git(repo, "merge", "--ff-only", REMOTE_MAIN)
        if done.returncode == 0:
            return
        output = done.stderr + done.stdout
        if attempt == attempts or not is_lock_contention(output):
            raise SyncError(f"git merge --ff-only origin/main failed: {output.strip()}")
        sleep(delay * attempt)


def head_of(repo: Path | str, ref: str) -> str:
    return git(repo, "rev-parse", ref).stdout.strip()


def sync_main_worktree(repo: Path | str, sleep: Callable[[float], object] = time.sleep) -> str:
    branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if branch != "main":
        raise SyncError(f"{repo} is on {branch or 'no branch'!r}, not main; restore it before syncing")
    fetch_main(repo, sleep=sleep)
    fast_forward(repo, sleep=sleep)
    if head_of(repo, "HEAD") != head_of(repo, REMOTE_MAIN):
        raise SyncError(f"{repo} is not identical to origin/main after the fast-forward")
    return head_of(repo, "HEAD")


def users_of(worktree: Path) -> list[str]:
    path = worktree.resolve()
    if path.name != "main" or path.parent.name not in TARGETS or path.parent.parent.name != "apps":
        return []
    # why: a launch rebuilds under this lock and has already asked; its own wrapper must not count against it
    is_launch = os.environ.get(harness_lock.RUNNER_IMAGE_LOCK_HELD_ENV) == "1"
    return engine_in_use.reasons(path.parents[2], is_launch=is_launch)


def sync_unused_main_worktree(worktree: Path) -> str:
    # why: the installed holon runs out of the main worktree, so new code there changes the engine of a live flow
    if users := users_of(worktree):
        raise EngineInUse(f"POSTPONED {worktree}: not fast-forwarded, holon is in use: {', '.join(users)}")
    return sync_main_worktree(worktree)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fast-forward main worktrees to origin/main without reading the shared FETCH_HEAD."
    )
    parser.add_argument("worktrees", nargs="+", type=Path)
    args = parser.parse_args(argv)
    failed = postponed = False
    for worktree in args.worktrees:
        try:
            print(f"{worktree}: {sync_unused_main_worktree(worktree)[:12]}")
        except EngineInUse as in_use:
            print(in_use, file=sys.stderr)
            postponed = True
        except SyncError as error:
            print(error, file=sys.stderr)
            failed = True
    return 1 if failed else IN_USE_EXIT if postponed else 0


if __name__ == "__main__":
    sys.exit(main())
