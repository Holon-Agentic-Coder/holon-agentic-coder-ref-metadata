#!/usr/bin/env python3
from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
Completed = subprocess.CompletedProcess[str]
Runner = Callable[..., Completed]


def utc_now() -> datetime:
    return datetime.now(UTC)


def utc_stamp() -> str:
    return utc_now().strftime(STAMP_FORMAT)


def run_captured(
    cmd: Sequence[str],
    cwd: Path | str | None = None,
    *,
    env: Mapping[str, str] | None = None,
    timeout: float | None = None,
    check: bool = False,
) -> Completed:
    return subprocess.run(list(cmd), cwd=cwd, env=env, timeout=timeout, capture_output=True, text=True, check=check)


def failure_text(done: Completed) -> str:
    return (done.stderr or done.stdout).strip()


def git(
    repo: Path | str,
    *arguments: str,
    check: bool = False,
    env: Mapping[str, str] | None = None,
    optional_locks: bool = True,
) -> Completed:
    lock_flags = [] if optional_locks else ["--no-optional-locks"]
    return run_captured(["git", *lock_flags, "-C", str(repo), *arguments], env=env, check=check)


def git_checked(
    repo: Path | str,
    *arguments: str,
    error: type[Exception] = RuntimeError,
    env: Mapping[str, str] | None = None,
) -> Completed:
    done = git(repo, *arguments, env=env)
    if done.returncode != 0:
        raise error(f"git {' '.join(arguments)} failed: {failure_text(done)}")
    return done


def git_stdout(repo: Path | str, *arguments: str) -> str | None:
    done = git(repo, *arguments)
    return done.stdout if done.returncode == 0 else None


def gh(
    *arguments: str,
    stdin: str | None = None,
    runner: Runner = subprocess.run,
    error: type[Exception] = RuntimeError,
) -> str:
    try:
        done = runner(["gh", *arguments], capture_output=True, text=True, input=stdin)
    except OSError as failure:
        raise error(f"gh {' '.join(arguments)}: {failure}") from failure
    if done.returncode != 0:
        raise error(f"gh {' '.join(arguments)} exited {done.returncode}: {failure_text(done)}")
    return done.stdout


def stdout_or_raise(cmd: Sequence[str], timeout: float = 60) -> str:
    done = run_captured(cmd, timeout=timeout)
    if done.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} exited {done.returncode}: {done.stderr.strip()[:200]}")
    return done.stdout


def run_cmd(cmd: Sequence[str], cwd: Path | None = None, check: bool = False) -> tuple[int, str, str]:
    try:
        done = run_captured(cmd, cwd=str(cwd) if cwd else None, check=check)
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        return 1, "", str(error)
    return done.returncode, done.stdout.strip(), done.stderr.strip()


def run_echoed(
    cmd: list[str],
    cwd: Path | str | None = None,
    dry_run: bool = False,
    check: bool = True,
    *,
    on_failure: Callable[[str], None],
) -> Completed:
    cmd_str = " ".join(cmd)
    if dry_run:
        print(f"  [DRY-RUN] (cwd={cwd or '.'}) {cmd_str}")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
    print(f"  --> {cmd_str}")
    done = subprocess.run(cmd, cwd=cwd, text=True, capture_output=False)
    if check and done.returncode != 0:
        on_failure(f"Command failed with exit code {done.returncode}: {cmd_str}")
        sys.exit(done.returncode)
    return done
