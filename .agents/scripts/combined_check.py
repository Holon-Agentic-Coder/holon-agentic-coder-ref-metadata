#!/usr/bin/env python3
from __future__ import annotations

import shlex
import shutil
import signal
import subprocess
import tempfile
import threading
import time
from collections.abc import Callable, Generator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import combined_check_ci
import main_ci_check
from combined_check_classify import (
    ERROR_LINE_LIMIT,
    FAILED_NODE,
    INFRA_FAILURE,
    OUTPUT_TAIL_LINES,
    SHORT_SUMMARY_HEADER,
    CombinedResult,
    SuiteOutcome,
    classify_environment_failure,
    cross_check_base_red,
    failed_node_ids,
    failure_summary,
    first_error_line,
    main_ci_state,
)
from harness_shell import git, git_checked, without_guard

__all__ = [
    "ERROR_LINE_LIMIT",
    "FAILED_NODE",
    "INFRA_FAILURE",
    "OUTPUT_TAIL_LINES",
    "SHORT_SUMMARY_HEADER",
    "CombinedCheckError",
    "CombinedResult",
    "SuiteOutcome",
    "classify_environment_failure",
    "cross_check_base_red",
    "failed_node_ids",
    "failure_summary",
    "first_error_line",
    "main_ci_check",
    "main_ci_state",
]

ROOT = Path(__file__).resolve().parents[2]
BASE_BRANCH = "main"
WORKTREE_PREFIX = "combined-check-"
STALE_WORKTREE_SECONDS = 3600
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


def pytest_rerun_command(node_ids: Sequence[str]) -> str:
    return "uv run pytest -q -rfE " + " ".join(shlex.quote(node) for node in node_ids)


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


def merge_env() -> dict[str, str]:
    return {**without_guard(), **MERGE_IDENTITY}


def git_output(cwd: Path, *arguments: str) -> str:
    return git_checked(cwd, *arguments, error=CombinedCheckError, env=merge_env()).stdout.strip()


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
        tree = git(worktree, "merge-tree", "--write-tree", current, candidate.head_sha, env=merge_env())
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


def shell(worktree: Path, command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, shell=True, cwd=worktree, env=without_guard(), capture_output=True, text=True)


def run_suites(
    worktree: Path, commands: dict[str, str], rerun_command: Callable[[Sequence[str]], str] = pytest_rerun_command
) -> SuiteOutcome:
    flaky: list[str] = []
    for name, command in commands.items():
        done = shell(worktree, command)
        if done.returncode == 0:
            continue
        output = done.stdout + done.stderr
        failed = failed_node_ids(output)
        if failed is None:
            summary = failure_summary(output)
            detail = f"{name} suite failed (exit {done.returncode})\n{summary}"
            return SuiteOutcome(False, detail, first_error=first_error_line(summary))
        rerun = shell(worktree, rerun_command(failed))
        if rerun.returncode != 0:
            summary = failure_summary(rerun.stdout + rerun.stderr)
            detail = (
                f"{name} suite failed (exit {done.returncode}) and its {len(failed)} failed tests "
                f"failed again on rerun\n{summary}"
            )
            return SuiteOutcome(False, detail, failed_tests=failed, first_error=first_error_line(summary))
        flaky.extend(failed)
    return SuiteOutcome(True, flaky=tuple(flaky))


def _is_stale_combined_worktree(path: Path, max_age_seconds: float, current_time: float) -> bool:
    scratch = path.parent
    if not scratch.name.startswith(WORKTREE_PREFIX):
        return False
    if not path.exists():
        return True
    try:
        return (current_time - scratch.stat().st_mtime) > max_age_seconds
    except OSError:
        return True


def prune_stale_worktrees(
    repo_dir: Path, max_age_seconds: float = STALE_WORKTREE_SECONDS, now: float | None = None
) -> list[Path]:
    listed = git(repo_dir, "worktree", "list", "--porcelain", env=merge_env())
    if listed.returncode != 0:
        return []
    current_time = time.time() if now is None else now
    pruned: list[Path] = []
    for line in listed.stdout.splitlines():
        if not line.startswith("worktree "):
            continue
        path = Path(line.removeprefix("worktree ").strip())
        if not _is_stale_combined_worktree(path, max_age_seconds, current_time):
            continue
        git(repo_dir, "worktree", "remove", "--force", str(path), env=merge_env())
        shutil.rmtree(path.parent, ignore_errors=True)
        pruned.append(path)
    git(repo_dir, "worktree", "prune", env=merge_env())
    return pruned


@contextmanager
def _worktree_signal_cleanup(cleanup: Callable[[], None]) -> Generator[None]:
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    previous: dict[signal.Signals, Any] = {}

    def handle(signum: int, _frame: Any) -> None:
        cleanup()
        raise SystemExit(128 + signum)

    for sig in (signal.SIGINT, signal.SIGTERM):
        previous[sig] = signal.getsignal(sig)
        signal.signal(sig, handle)
    try:
        yield
    finally:
        for sig, old in previous.items():
            signal.signal(sig, old)


def _run_in_worktree(
    repo_dir: Path,
    worktree: Path,
    base_sha: str,
    candidates: Sequence[Candidate],
    commands: dict[str, str],
    rerun_command: Callable[[Sequence[str]], str],
    is_superseded: Callable[[], str | None] | None,
    ci_runner: Callable[..., tuple[str, tuple[str, ...] | str, str] | None] | None,
    affected_only: bool,
) -> CombinedResult:
    numbers = tuple(c.number for c in candidates)
    git_output(repo_dir, "worktree", "add", "--quiet", "--detach", str(worktree), base_sha)
    conflict = merge_prefix(worktree, base_sha, candidates)
    if conflict is not None:
        return CombinedResult(
            False,
            base_sha,
            numbers,
            f"PR #{conflict} does not merge onto origin/main plus the PRs before it",
            breaking_pr=conflict,
        )
    if is_superseded is not None and (reason := is_superseded()) is not None:
        return CombinedResult(False, base_sha, numbers, reason, superseded=True)
    ci_fn = ci_runner or combined_check_ci.resolve_ci_verdict
    if (ci_runner is not None or any("pytest" in c and "-m " in c for c in commands.values())) and (
        verdict := ci_fn(worktree, repo_dir, base_sha, numbers, is_superseded=is_superseded)
    ) is not None:
        return combined_check_ci.ci_verdict_result(base_sha, numbers, verdict)
    effective = combined_check_ci.affected_suite_commands(worktree, base_sha, commands, force=affected_only)
    outcome = run_suites(worktree, effective, rerun_command)
    if outcome.green:
        return CombinedResult(True, base_sha, numbers, "combined suites green", flaky=outcome.flaky)
    return combined_check_ci.bisect_or_env_result(
        worktree,
        base_sha,
        candidates,
        effective,
        rerun_command,
        outcome,
        is_superseded,
        merge_prefix=merge_prefix,
        run_suites=run_suites,
        first_red_prefix=first_red_prefix,
    )


def run(
    repo_dir: Path,
    candidates: Sequence[Candidate],
    commands: dict[str, str],
    rerun_command: Callable[[Sequence[str]], str] = pytest_rerun_command,
    *,
    is_superseded: Callable[[], str | None] | None = None,
    ci_runner: Callable[..., tuple[str, tuple[str, ...] | str, str] | None] | None = None,
    affected_only: bool = False,
) -> CombinedResult:
    if not candidates:
        raise CombinedCheckError("no ready PRs to combine")
    if not commands:
        raise CombinedCheckError("no suites to run")
    prune_stale_worktrees(repo_dir)
    base_sha = fetch_candidates(repo_dir, candidates)
    scratch = Path(tempfile.mkdtemp(prefix=WORKTREE_PREFIX))
    worktree = scratch / "tree"

    def cleanup() -> None:
        git(repo_dir, "worktree", "remove", "--force", str(worktree), env=merge_env())
        shutil.rmtree(scratch, ignore_errors=True)
        git(repo_dir, "worktree", "prune", env=merge_env())

    with _worktree_signal_cleanup(cleanup):
        try:
            return _run_in_worktree(
                repo_dir,
                worktree,
                base_sha,
                candidates,
                commands,
                rerun_command,
                is_superseded,
                ci_runner,
                affected_only,
            )
        finally:
            cleanup()
