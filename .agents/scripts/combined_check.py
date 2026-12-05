#!/usr/bin/env python3
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_BRANCH = "main"
OUTPUT_TAIL_LINES = 40
SUITES = {
    "holon-agentic-coder": {
        "unit": 'uv sync --locked && uv run pytest -n auto -q -m "not integration_test and not stress"',
        "integration": 'uv sync --locked && uv run pytest -q -m "integration_test"',
    },
    "holon-coherence": {
        "unit": "uv sync && uv run task test",
        "integration": "uv sync && uv run task test-docker",
    },
}
DEFAULT_SUITES = ("unit", "integration")
MERGE_IDENTITY = {
    "GIT_AUTHOR_NAME": "combined-check",
    "GIT_AUTHOR_EMAIL": "combined-check@localhost",
    "GIT_COMMITTER_NAME": "combined-check",
    "GIT_COMMITTER_EMAIL": "combined-check@localhost",
}


class CombinedCheckError(RuntimeError):
    pass


@dataclass(frozen=True)
class Candidate:
    number: int
    head_ref: str
    head_sha: str


@dataclass(frozen=True)
class CombinedResult:
    green: bool
    base_sha: str
    merged: tuple[int, ...]
    reason: str
    breaking_pr: int | None = None
    base_red: bool = False
    output_tail: str = ""


def suite_commands(repo: str, names: Sequence[str] = DEFAULT_SUITES) -> dict[str, str]:
    known = SUITES.get(repo.rsplit("/", 1)[-1])
    if known is None:
        raise CombinedCheckError(f"no suite registry entry for {repo}; refusing to report a batch ready")
    unknown = [name for name in names if name not in known]
    if unknown:
        raise CombinedCheckError(f"unknown suites for {repo}: {unknown}")
    return {name: known[name] for name in names}


def default_target_dir(repo: str) -> Path:
    return ROOT / "apps" / repo.rsplit("/", 1)[-1] / "main"


def first_red_prefix(count: int, prefix_is_green: Callable[[int], bool]) -> int:
    if not prefix_is_green(0):
        return 0
    low, high = 0, count
    while high - low > 1:
        middle = (low + high) // 2
        if prefix_is_green(middle):
            low = middle
        else:
            high = middle
    return high


def git(cwd: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *arguments], cwd=cwd, capture_output=True, text=True, env={**os.environ, **MERGE_IDENTITY}
    )


def git_output(cwd: Path, *arguments: str) -> str:
    done = git(cwd, *arguments)
    if done.returncode != 0:
        raise CombinedCheckError(f"git {' '.join(arguments)} failed: {(done.stderr or done.stdout).strip()}")
    return done.stdout.strip()


def fetch_candidates(repo_dir: Path, candidates: Sequence[Candidate]) -> str:
    refspecs = [f"+refs/heads/{BASE_BRANCH}:refs/remotes/origin/{BASE_BRANCH}"]
    refspecs += [f"+refs/heads/{c.head_ref}:refs/remotes/origin/{c.head_ref}" for c in candidates]
    git_output(repo_dir, "fetch", "--quiet", "origin", *refspecs)
    for candidate in candidates:
        fetched = git_output(repo_dir, "rev-parse", f"refs/remotes/origin/{candidate.head_ref}")
        if fetched != candidate.head_sha:
            raise CombinedCheckError(
                f"PR #{candidate.number} head moved: readiness saw {candidate.head_sha[:8]}, origin has {fetched[:8]}"
            )
    return git_output(repo_dir, "rev-parse", f"refs/remotes/origin/{BASE_BRANCH}")


def merge_prefix(worktree: Path, base_sha: str, candidates: Sequence[Candidate]) -> int | None:
    current = base_sha
    for candidate in candidates:
        tree = git(worktree, "merge-tree", "--write-tree", current, candidate.head_sha)
        if tree.returncode != 0:
            return candidate.number
        tree_sha = tree.stdout.split("\n", 1)[0].strip()
        current = git_output(
            worktree,
            "commit-tree",
            tree_sha,
            "-p",
            current,
            "-p",
            candidate.head_sha,
            "-m",
            f"combined #{candidate.number}",
        )
    git_output(worktree, "checkout", "--quiet", "--force", "--detach", current)
    git_output(worktree, "clean", "--quiet", "-fd")
    return None


def run_suites(worktree: Path, commands: dict[str, str]) -> tuple[bool, str]:
    for name, command in commands.items():
        done = subprocess.run(command, shell=True, cwd=worktree, capture_output=True, text=True)
        if done.returncode != 0:
            tail = "\n".join((done.stdout + done.stderr).splitlines()[-OUTPUT_TAIL_LINES:])
            return False, f"{name} suite failed (exit {done.returncode})\n{tail}"
    return True, ""


def run(repo_dir: Path, candidates: Sequence[Candidate], commands: dict[str, str]) -> CombinedResult:
    if not candidates:
        raise CombinedCheckError("no ready PRs to combine")
    if not commands:
        raise CombinedCheckError("no suites to run")
    base_sha = fetch_candidates(repo_dir, candidates)
    numbers = tuple(c.number for c in candidates)
    scratch = Path(tempfile.mkdtemp(prefix="combined-check-"))
    worktree = scratch / "tree"
    git_output(repo_dir, "worktree", "add", "--quiet", "--detach", str(worktree), base_sha)
    try:
        conflict = merge_prefix(worktree, base_sha, candidates)
        if conflict is not None:
            return CombinedResult(
                False,
                base_sha,
                numbers,
                f"PR #{conflict} does not merge onto origin/main plus the PRs before it",
                breaking_pr=conflict,
            )
        green, detail = run_suites(worktree, commands)
        if green:
            return CombinedResult(True, base_sha, numbers, "combined suites green")

        def prefix_is_green(count: int) -> bool:
            return merge_prefix(worktree, base_sha, candidates[:count]) is None and run_suites(worktree, commands)[0]

        first_red = first_red_prefix(len(candidates), prefix_is_green)
        if first_red == 0:
            return CombinedResult(
                False, base_sha, numbers, "origin/main itself is red", base_red=True, output_tail=detail
            )
        breaking = candidates[first_red - 1].number
        return CombinedResult(
            False,
            base_sha,
            numbers,
            f"adding PR #{breaking} turns the combined suites red",
            breaking_pr=breaking,
            output_tail=detail,
        )
    finally:
        git(repo_dir, "worktree", "remove", "--force", str(worktree))
        shutil.rmtree(scratch, ignore_errors=True)
        git(repo_dir, "worktree", "prune")
