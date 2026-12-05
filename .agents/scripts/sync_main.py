#!/usr/bin/env python3
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

REMOTE_MAIN = "refs/remotes/origin/main"
FETCH_REFSPEC = f"+refs/heads/main:{REMOTE_MAIN}"
FETCH_ATTEMPTS = 5
MERGE_ATTEMPTS = 2
RETRY_SECONDS = 2.0
LOCK_CONTENTION = (
    "cannot lock ref",
    ".lock': file exists",
    "unable to create",
    "unable to update local ref",
    "another git process seems to be running",
)


class SyncError(RuntimeError):
    pass


def git(repo, *arguments):
    return subprocess.run(["git", *arguments], cwd=repo, capture_output=True, text=True)


def is_lock_contention(output):
    lowered = output.lower()
    return any(marker in lowered for marker in LOCK_CONTENTION)


def fetch_main(repo, attempts=FETCH_ATTEMPTS, delay=RETRY_SECONDS, sleep=time.sleep):
    for attempt in range(1, attempts + 1):
        done = git(repo, "fetch", "--no-write-fetch-head", "origin", FETCH_REFSPEC)
        if done.returncode == 0:
            return
        output = done.stderr + done.stdout
        if attempt == attempts or not is_lock_contention(output):
            raise SyncError(f"git fetch origin main failed: {output.strip()}")
        sleep(delay * attempt)


def fast_forward(repo, attempts=MERGE_ATTEMPTS, delay=RETRY_SECONDS, sleep=time.sleep):
    for attempt in range(1, attempts + 1):
        done = git(repo, "merge", "--ff-only", REMOTE_MAIN)
        if done.returncode == 0:
            return
        output = done.stderr + done.stdout
        if attempt == attempts or not is_lock_contention(output):
            raise SyncError(f"git merge --ff-only origin/main failed: {output.strip()}")
        sleep(delay * attempt)


def head_of(repo, ref):
    return git(repo, "rev-parse", ref).stdout.strip()


def sync_main_worktree(repo, sleep=time.sleep):
    branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if branch != "main":
        raise SyncError(f"{repo} is on {branch or 'no branch'!r}, not main; restore it before syncing")
    fetch_main(repo, sleep=sleep)
    fast_forward(repo, sleep=sleep)
    if head_of(repo, "HEAD") != head_of(repo, REMOTE_MAIN):
        raise SyncError(f"{repo} is not identical to origin/main after the fast-forward")
    return head_of(repo, "HEAD")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Fast-forward main worktrees to origin/main without reading the shared FETCH_HEAD."
    )
    parser.add_argument("worktrees", nargs="+", type=Path)
    args = parser.parse_args(argv)
    failed = False
    for worktree in args.worktrees:
        try:
            print(f"{worktree}: {sync_main_worktree(worktree)[:12]}")
        except SyncError as error:
            print(error, file=sys.stderr)
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
