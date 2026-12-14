#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

import harness_lock
import install_git_hooks
import staged_validation
from harness_shell import git, git_checked

PROTECTED_BRANCHES = {"main", "master"}
HARNESS_COMMIT_ENV = "HOLON_HARNESS_COMMIT"
INDEX_WAIT_SECONDS = 120
POLL_SECONDS = 0.5


class HarnessCommitError(RuntimeError):
    pass


def repo_root(start: Path | str) -> Path:
    return Path(git_checked(start, "rev-parse", "--show-toplevel", error=HarnessCommitError).stdout.strip())


def current_branch(repo: Path) -> str:
    return git_checked(repo, "rev-parse", "--abbrev-ref", "HEAD", error=HarnessCommitError).stdout.strip()


def relative_paths(repo: Path, paths: Sequence[str]) -> list[str]:
    if not paths:
        raise HarnessCommitError("no paths given; name every file to commit")
    resolved = []
    for raw in paths:
        absolute = (Path(raw) if Path(raw).is_absolute() else repo / raw).resolve()
        if absolute.is_dir():
            raise HarnessCommitError(f"{raw} is a directory; name files explicitly")
        try:
            resolved.append(str(absolute.relative_to(repo.resolve())))
        except ValueError:
            raise HarnessCommitError(f"{raw} is outside the repository") from None
    return resolved


def index_is_empty(repo: Path) -> bool:
    return git(repo, "diff", "--cached", "--quiet").returncode == 0


def wait_for_empty_index(repo: Path, timeout: float) -> None:
    deadline = time.monotonic() + timeout
    while not index_is_empty(repo):
        if time.monotonic() >= deadline:
            staged = git_checked(repo, "diff", "--cached", "--name-only", error=HarnessCommitError).stdout.split()
            raise HarnessCommitError(f"index not empty after {timeout}s (another agent staged: {staged})")
        time.sleep(POLL_SECONDS)


def prettier_format(repo: Path, paths: Sequence[str]) -> None:
    markdown = [path for path in paths if path.endswith(".md") and (repo / path).exists()]
    if not markdown:
        return
    done = subprocess.run(
        ["npx", "--yes", "prettier", "--write", *markdown],
        cwd=repo,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if done.returncode != 0:
        raise HarnessCommitError(f"prettier failed: {(done.stderr or done.stdout).strip()}")


def _commit_env() -> dict[str, str]:
    return {**os.environ, HARNESS_COMMIT_ENV: "1"}


def unstage_everything(repo: Path) -> None:
    git(repo, "reset", "-q", env=_commit_env())


def stage_named_paths(repo: Path, paths: Sequence[str]) -> None:
    git_checked(repo, "add", "--", *paths, error=HarnessCommitError, env=_commit_env())
    if index_is_empty(repo):
        raise HarnessCommitError("nothing to commit for the named paths")


def refuse_invalid_staged_content(repo: Path) -> None:
    problems = staged_validation.staged_problems(repo)
    if problems:
        raise HarnessCommitError("staged content failed validation:\n" + "\n".join(problems))


def push_with_rebase(repo: Path, branch: str) -> None:
    pushed = git(repo, "push", "origin", branch, env=_commit_env())
    if pushed.returncode == 0:
        return
    git_checked(repo, "pull", "--rebase", "origin", branch, error=HarnessCommitError, env=_commit_env())
    git_checked(repo, "push", "origin", branch, error=HarnessCommitError, env=_commit_env())


def refuse_uninstalled_hooks(repo: Path) -> None:
    if not (repo / ".agents" / "hooks").is_dir():
        return
    problems = install_git_hooks.check_hooks_installed(repo)
    if problems:
        raise HarnessCommitError("git hooks are missing or stale:\n" + "\n".join(problems))


def commit_and_push(
    repo: Path,
    message: str,
    paths: Sequence[str],
    push: bool = True,
    formatter: Callable[[Path, Sequence[str]], None] = prettier_format,
    index_wait: float = INDEX_WAIT_SECONDS,
) -> str:
    branch = current_branch(repo)
    if branch in PROTECTED_BRANCHES or branch == "HEAD":
        raise HarnessCommitError(f"refusing to commit on {branch}")
    refuse_uninstalled_hooks(repo)
    named = relative_paths(repo, paths)
    with harness_lock.exclusive_harness_lock(repo):
        wait_for_empty_index(repo, index_wait)
        try:
            formatter(repo, named)
            stage_named_paths(repo, named)
            refuse_invalid_staged_content(repo)
            git_checked(repo, "commit", "-q", "-m", message, "--", *named, error=HarnessCommitError, env=_commit_env())
        except BaseException:  # why: an interrupted commit must not leave our paths staged for the next agent
            unstage_everything(repo)
            raise
        sha = git_checked(repo, "rev-parse", "--short", "HEAD", error=HarnessCommitError).stdout.strip()
        if push:
            push_with_rebase(repo, branch)
    return sha


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Serialised commit path for the shared harness branch.")
    parser.add_argument("message")
    parser.add_argument("paths", nargs="*")
    parser.add_argument("--no-push", action="store_true")
    args = parser.parse_args(argv)
    try:
        sha = commit_and_push(repo_root(Path.cwd()), args.message, args.paths, push=not args.no_push)
    except (HarnessCommitError, harness_lock.HarnessLockTimeout) as error:
        print(error, file=sys.stderr)
        return 1
    print(sha)
    return 0


if __name__ == "__main__":
    sys.exit(main())
