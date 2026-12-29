#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from typing import TextIO

CLI_DESCRIPTION = """\
Shared wait primitive for the harness.

Replaces the hand-written polling loops that sessions used to re-type for every wait. Waiting costs zero model
tokens: the caller runs this as one blocking (or background) command and branches on its exit status.

Both subcommands listen to GitHub events (``gh event listen``) and read the state only at the start, after
each (re)attaching and after an event. When GitHub refuses the listener they say so and poll. ``--poll``
polls from the start.

Subcommands and exit codes:

``ci <repo> <pr> [--sha SHA]``
    Reads ``gh pr checks <pr> --repo <repo>``; polling adds ``--watch``.
    0 all checks passed, 1 a check failed, 2 timeout, 3 the PR head is not (or is no longer) ``--sha``.

``merged <repo> <pr>``
    Reads ``gh api repos/<repo>/pulls/<pr>``; polling reads ``gh pr view``.
    0 merged, 1 closed without merging, 2 timeout.

Exit code 4 is reserved for usage and ``gh`` errors that are not a CI result (for example authentication failure).
Every line this script prints is passed through :func:`redact`, so a token echoed by ``gh`` never reaches a log.
"""

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_TIMEOUT = 2
EXIT_SUPERSEDED = 3
EXIT_ERROR = 4
CHECKS_PENDING = 8

TOKEN_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"gh[opsur]_[0-9A-Za-z]{16,}"),
    re.compile(r"github_pat_[0-9A-Za-z_]{20,}"),
    re.compile(r"sk-ant-[0-9A-Za-z\-_]{10,}"),
)
REDACTED = "[REDACTED]"

NO_CHECKS_MARKER = "no checks reported"
OUTPUT_TAIL_LINES = 40

Runner = Callable[[Sequence[str], float | None], subprocess.CompletedProcess[str]]


def redact(text: str) -> str:
    for pattern in TOKEN_PATTERNS:
        text = pattern.sub(REDACTED, text)
    return text


def run_gh(args: Sequence[str], timeout: float | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["gh", *args], capture_output=True, text=True, timeout=timeout, check=False)


def emit_redacted(message: str, stream: TextIO | None = None) -> None:
    print(redact(message), file=stream or sys.stdout, flush=True)


def pr_head(repo: str, pr: int, runner: Runner) -> str | None:
    proc = runner(["pr", "view", str(pr), "--repo", repo, "--json", "headRefOid"], 60)
    if proc.returncode != 0:
        emit_redacted(f"gh pr view failed: {proc.stderr.strip()}", sys.stderr)
        return None
    try:
        return json.loads(proc.stdout)["headRefOid"]
    except (json.JSONDecodeError, KeyError, TypeError):
        emit_redacted("gh pr view returned unparsable output", sys.stderr)
        return None


def wait_ci(
    repo: str,
    pr: int,
    sha: str | None,
    timeout: float,
    interval: int,
    runner: Runner = run_gh,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> int:
    deadline = clock() + timeout
    if sha is not None:
        mismatch = _head_mismatch_before_wait(repo, pr, sha, runner)
        if mismatch is not None:
            return mismatch

    watched = _watch_checks(repo, pr, timeout, interval, deadline, runner, sleep, clock)
    if isinstance(watched, int):
        return watched

    if sha is not None:
        head = pr_head(repo, pr, runner)
        if head != sha:
            emit_redacted(f"superseded: PR head moved to {head} while waiting on {sha}")
            return EXIT_SUPERSEDED
    if watched.returncode == 0:
        emit_redacted(f"ci passed: {repo}#{pr}")
        return EXIT_OK
    emit_redacted(f"ci failed: {repo}#{pr}")
    return EXIT_FAILED


def look_at_ci(repo: str, pr: int, sha: str | None, runner: Runner = run_gh) -> int | None:
    if sha is not None and (mismatch := _head_mismatch_before_wait(repo, pr, sha, runner)) is not None:
        return mismatch
    proc = runner(["pr", "checks", str(pr), "--repo", repo], 60)
    if proc.returncode == CHECKS_PENDING or NO_CHECKS_MARKER in ((proc.stdout or "") + (proc.stderr or "")).lower():
        return None
    emit_redacted((proc.stdout or proc.stderr or "").strip())
    if _is_gh_error(proc):
        emit_redacted(f"gh pr checks exited {proc.returncode} without a result", sys.stderr)
        return EXIT_ERROR
    if sha is not None and (mismatch := _head_mismatch_before_wait(repo, pr, sha, runner)) is not None:
        return mismatch
    emit_redacted(f"ci {'passed' if proc.returncode == 0 else 'failed'}: {repo}#{pr}")
    return EXIT_OK if proc.returncode == 0 else EXIT_FAILED


def _head_mismatch_before_wait(repo: str, pr: int, sha: str, runner: Runner) -> int | None:
    head = pr_head(repo, pr, runner)
    if head is None:
        return EXIT_ERROR
    if head != sha:
        emit_redacted(f"superseded: PR head is {head}, not {sha}")
        return EXIT_SUPERSEDED
    return None


def _is_gh_error(proc: subprocess.CompletedProcess[str]) -> bool:
    if proc.returncode not in (0, 1):
        return True
    return proc.returncode == 1 and not (proc.stdout or "").strip()


def _watch_checks(
    repo: str,
    pr: int,
    timeout: float,
    interval: int,
    deadline: float,
    runner: Runner,
    sleep: Callable[[float], None],
    clock: Callable[[], float],
) -> int | subprocess.CompletedProcess[str]:
    while True:
        remaining = deadline - clock()
        if remaining <= 0:
            emit_redacted(f"timeout: checks for {repo}#{pr} did not finish within {int(timeout)}s")
            return EXIT_TIMEOUT
        args = ["pr", "checks", str(pr), "--repo", repo, "--watch", "--fail-fast", "--interval", str(interval)]
        try:
            proc = runner(args, remaining)
        except subprocess.TimeoutExpired:
            emit_redacted(f"timeout: checks for {repo}#{pr} did not finish within {int(timeout)}s")
            return EXIT_TIMEOUT
        output = (proc.stdout or "") + (proc.stderr or "")
        if NO_CHECKS_MARKER in output.lower():
            # why: a fresh push has not registered its check runs yet, so ask again until the deadline
            sleep(min(interval, max(deadline - clock(), 0)))
            continue
        if output.strip():
            # why: watch mode reprints the table on every refresh, so the last snapshot is the result
            emit_redacted("\n".join(output.strip().splitlines()[-OUTPUT_TAIL_LINES:]))
        if _is_gh_error(proc):
            # why: exit 1 with no checks table is a gh error (auth, unknown PR), not a failed check
            emit_redacted(f"gh pr checks exited {proc.returncode} without a result", sys.stderr)
            return EXIT_ERROR
        return proc


def wait_merged(
    repo: str,
    pr: int,
    timeout: float,
    interval: int,
    runner: Runner = run_gh,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> int:
    deadline = clock() + timeout
    while True:
        proc = runner(["pr", "view", str(pr), "--repo", repo, "--json", "state,mergeCommit"], 60)
        if proc.returncode == 0:
            try:
                data = json.loads(proc.stdout)
            except json.JSONDecodeError:
                data = {}
            state = str(data.get("state", "")).upper()
            if state == "MERGED":
                commit = (data.get("mergeCommit") or {}).get("oid", "")
                emit_redacted(f"merged: {repo}#{pr} merge_commit={commit}")
                return EXIT_OK
            if state == "CLOSED":
                emit_redacted(f"closed without merge: {repo}#{pr}")
                return EXIT_FAILED
        else:
            # why: a transient gh failure is not a verdict
            emit_redacted(f"gh pr view failed (will retry): {proc.stderr.strip()}", sys.stderr)
        remaining = deadline - clock()
        if remaining <= 0:
            emit_redacted(f"timeout: {repo}#{pr} still open after {int(timeout)}s")
            return EXIT_TIMEOUT
        sleep(min(interval, remaining))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=CLI_DESCRIPTION, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    ci = sub.add_parser("ci", help="wait for a PR's CI checks (0 pass, 1 fail, 2 timeout, 3 superseded)")
    ci.add_argument("repo", help="OWNER/REPO")
    ci.add_argument("pr", type=int)
    ci.add_argument("--sha", help="only accept a result for this head SHA")
    ci.add_argument("--timeout", type=float, default=3600, help="seconds (default 3600)")
    ci.add_argument("--interval", type=int, default=30, help="seconds between polls when polling (default 30)")

    merged = sub.add_parser("merged", help="wait for a PR to merge (0 merged, 1 closed, 2 timeout)")
    merged.add_argument("repo", help="OWNER/REPO")
    merged.add_argument("pr", type=int)
    merged.add_argument("--timeout", type=float, default=86400, help="seconds (default 86400)")
    merged.add_argument("--interval", type=int, default=60, help="seconds between polls when polling (default 60)")
    for command in (ci, merged):
        command.add_argument("--poll", action="store_true", help="poll instead of listening to GitHub events")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return _wait(args)
    except FileNotFoundError as failure:
        emit_redacted(f"gh could not be started: {failure}", sys.stderr)
        return EXIT_ERROR


def _wait(args: argparse.Namespace) -> int:
    if not args.poll:
        # why: wait_push reads this module, so it can only be loaded once this one is complete
        import wait_push

        wait_push.end_listeners_when_stopped()
        if args.command == "ci":
            return wait_push.ci(args.repo, args.pr, args.sha, args.timeout, args.interval)
        return wait_push.merged(args.repo, args.pr, args.timeout, args.interval)
    if args.command == "ci":
        return wait_ci(args.repo, args.pr, args.sha, args.timeout, args.interval)
    return wait_merged(args.repo, args.pr, args.timeout, args.interval)


if __name__ == "__main__":
    sys.exit(main())
