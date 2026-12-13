from __future__ import annotations

import re
import shlex
import subprocess
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import main_ci_check
from combined_check_classify import CombinedResult, SuiteOutcome, classify_environment_failure
from harness_shell import git

GITHUB_REMOTE_RE = re.compile(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$")
TEST_FILE_NAME = re.compile(r"(?:^|/)(?:test_[^/]+|[^/]+_test)\.py$")
CI_POLL_SECONDS = 20.0
CI_TIMEOUT_SECONDS = 30 * 60.0
CI_NO_RUNS_GRACE_SECONDS = 60.0


def github_repo_from_remote(repo_dir: Path) -> str | None:
    done = git(repo_dir, "remote", "get-url", "origin")
    if done.returncode != 0:
        return None
    match = GITHUB_REMOTE_RE.search(done.stdout.strip())
    return match.group(1) if match else None


def changed_files_since(worktree: Path, base_sha: str, target_sha: str = "HEAD") -> list[str]:
    done = git(worktree, "diff", "--name-only", base_sha, target_sha)
    if done.returncode != 0:
        return []
    return [line.strip() for line in done.stdout.splitlines() if line.strip()]


def _all_test_files(worktree: Path) -> list[Path]:
    found: list[Path] = []
    for path in sorted(worktree.rglob("*.py")):
        rel = path.relative_to(worktree).as_posix()
        if ".venv/" in rel or "__pycache__/" in rel:
            continue
        if TEST_FILE_NAME.search(rel):
            found.append(path)
    return found


def affected_test_paths(worktree: Path, base_sha: str, target_sha: str = "HEAD") -> list[str]:
    changed = changed_files_since(worktree, base_sha, target_sha)
    if not changed:
        return []
    selected: set[str] = set()
    stems: set[str] = set()
    for rel in changed:
        if TEST_FILE_NAME.search(rel) and (worktree / rel).is_file():
            selected.add(rel)
        if rel.endswith(".py"):
            stem = Path(rel).stem
            if stem not in {"__init__", "conftest"}:
                stems.add(stem)
    if not stems:
        return sorted(selected)
    stem_re = re.compile(r"\b(?:" + "|".join(re.escape(s) for s in sorted(stems)) + r")\b")
    for test_path in _all_test_files(worktree):
        rel = test_path.relative_to(worktree).as_posix()
        if rel in selected:
            continue
        try:
            text = test_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if stem_re.search(text):
            selected.add(rel)
    return sorted(selected)


def _is_integration_test(worktree: Path, rel: str) -> bool:
    if "integration" in rel:
        return True
    try:
        return "integration_test" in (worktree / rel).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False


def _rewrite_suite_command(
    name: str, command: str, unit_tests: list[str], integration_tests: list[str]
) -> str | None:
    if name == "unit" and "pytest" in command:
        quoted = " ".join(shlex.quote(path) for path in unit_tests)
        return f'uv sync --locked && uv run pytest -n auto -q -m "not integration_test and not stress" {quoted}'
    if name == "integration" and "pytest" in command:
        if not integration_tests:
            return None
        quoted = " ".join(shlex.quote(path) for path in integration_tests)
        return f'uv sync --locked && uv run pytest -q -m "integration_test" {quoted}'
    return command


def _no_tests_fallback(worktree: Path, base_sha: str, target_sha: str, commands: dict[str, str]) -> dict[str, str]:
    changed = changed_files_since(worktree, base_sha, target_sha)
    if changed and all(path.endswith(".md") for path in changed):
        return {}
    return commands


def affected_suite_commands(
    worktree: Path,
    base_sha: str,
    commands: dict[str, str],
    *,
    target_sha: str = "HEAD",
    force: bool = False,
) -> dict[str, str]:
    if not force and not any("pytest" in cmd and "-m " in cmd for cmd in commands.values()):
        return commands
    tests = affected_test_paths(worktree, base_sha, target_sha)
    if not tests:
        return _no_tests_fallback(worktree, base_sha, target_sha, commands)
    integration_tests = [path for path in tests if _is_integration_test(worktree, path)]
    unit_tests = [path for path in tests if path not in integration_tests] or tests
    rewritten: dict[str, str] = {}
    for name, command in commands.items():
        if (updated := _rewrite_suite_command(name, command, unit_tests, integration_tests)) is not None:
            rewritten[name] = updated
    return rewritten


def throwaway_branch_name(numbers: Sequence[int]) -> str:
    return f"batch/{'-'.join(str(number) for number in numbers)}"


def poll_throwaway_branch_ci(
    api: main_ci_check.Api,
    repo: str,
    head_sha: str,
    *,
    is_superseded: Callable[[], str | None] | None = None,
    timeout_seconds: float = CI_TIMEOUT_SECONDS,
    poll_seconds: float = CI_POLL_SECONDS,
    no_runs_timeout_seconds: float = CI_NO_RUNS_GRACE_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> tuple[str, tuple[str, ...] | str]:
    started = clock()
    deadline = started + timeout_seconds
    while True:
        if is_superseded is not None and (reason := is_superseded()) is not None:
            return "superseded", reason
        ci = main_ci_check.commit_ci(api, repo, head_sha)
        if ci.state == main_ci_check.GREEN:
            return "green", ()
        if ci.state == main_ci_check.RED:
            return "red", ci.failing
        now = clock()
        if not ci.has_runs and now - started >= no_runs_timeout_seconds:
            return "no_runs", ()
        if now >= deadline:
            return "pending", ()
        sleep(poll_seconds)


def run_throwaway_branch_ci(
    worktree: Path,
    repo: str,
    numbers: Sequence[int],
    head_sha: str,
    *,
    is_superseded: Callable[[], str | None] | None = None,
    api: main_ci_check.Api = main_ci_check.gh_api,
    timeout_seconds: float = CI_TIMEOUT_SECONDS,
    poll_seconds: float = CI_POLL_SECONDS,
    no_runs_timeout_seconds: float = CI_NO_RUNS_GRACE_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    git_fn: Callable[..., subprocess.CompletedProcess[str]] = git,
) -> tuple[str, tuple[str, ...] | str, str] | None:
    branch = throwaway_branch_name(numbers)
    pushed = git_fn(worktree, "push", "--force", "--quiet", "origin", f"HEAD:refs/heads/{branch}")
    if pushed.returncode != 0:
        return None
    try:
        status, detail = poll_throwaway_branch_ci(
            api,
            repo,
            head_sha,
            is_superseded=is_superseded,
            timeout_seconds=timeout_seconds,
            poll_seconds=poll_seconds,
            no_runs_timeout_seconds=no_runs_timeout_seconds,
            sleep=sleep,
            clock=clock,
        )
    finally:
        git_fn(worktree, "push", "--quiet", "origin", "--delete", branch)
    if status == "no_runs":
        return None
    return status, detail, branch


def resolve_ci_verdict(
    worktree: Path,
    repo_dir: Path,
    base_sha: str,
    numbers: Sequence[int],
    *,
    is_superseded: Callable[[], str | None] | None = None,
    api: main_ci_check.Api = main_ci_check.gh_api,
    timeout_seconds: float = CI_TIMEOUT_SECONDS,
    poll_seconds: float = CI_POLL_SECONDS,
    no_runs_timeout_seconds: float = CI_NO_RUNS_GRACE_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> tuple[str, tuple[str, ...] | str, str] | None:
    repo = github_repo_from_remote(repo_dir)
    if repo is None:
        return None
    head_sha = git(worktree, "rev-parse", "HEAD").stdout.strip()
    if not head_sha:
        return None
    return run_throwaway_branch_ci(
        worktree,
        repo,
        numbers,
        head_sha,
        is_superseded=is_superseded,
        api=api,
        timeout_seconds=timeout_seconds,
        poll_seconds=poll_seconds,
        no_runs_timeout_seconds=no_runs_timeout_seconds,
        sleep=sleep,
        clock=clock,
    )


def ci_verdict_result(
    base_sha: str, numbers: tuple[int, ...], verdict: tuple[str, tuple[str, ...] | str, str]
) -> CombinedResult:
    status, detail, branch = verdict
    if status == "superseded":
        return CombinedResult(False, base_sha, numbers, str(detail), superseded=True)
    if status == "green":
        return CombinedResult(True, base_sha, numbers, f"combined CI green on throwaway branch {branch}")
    if status == "pending":
        return CombinedResult(False, base_sha, numbers, f"combined CI still pending on throwaway branch {branch}")
    failing = tuple(detail) if isinstance(detail, tuple) else ()
    first_err = f"CI failed: {', '.join(failing)}" if failing else "CI failed"
    return CombinedResult(
        False,
        base_sha,
        numbers,
        f"combined CI red on throwaway branch {branch}",
        failed_tests=failing,
        first_error=first_err,
    )


def bisect_or_env_result(
    worktree: Path,
    base_sha: str,
    candidates: Sequence[Any],
    commands: dict[str, str],
    rerun_command: Callable[[Sequence[str]], str],
    outcome: SuiteOutcome,
    is_superseded: Callable[[], str | None] | None,
    *,
    merge_prefix: Callable[[Path, str, Sequence[Any]], int | None],
    run_suites: Callable[[Path, dict[str, str], Callable[[Sequence[str]], str]], SuiteOutcome],
    first_red_prefix: Callable[[int, Callable[[int], bool]], int],
) -> CombinedResult:
    numbers = tuple(c.number for c in candidates)
    if env_cause := classify_environment_failure(outcome.detail):
        return CombinedResult(
            False,
            base_sha,
            numbers,
            f"environment failure: {env_cause}",
            output_tail=outcome.detail,
            failed_tests=outcome.failed_tests,
            first_error=outcome.first_error,
            environment_cause=env_cause,
        )
    if is_superseded is not None and (reason := is_superseded()) is not None:
        return CombinedResult(False, base_sha, numbers, reason, superseded=True)

    def prefix_is_green(count: int) -> bool:
        if is_superseded is not None and is_superseded() is not None:
            return True
        return (
            merge_prefix(worktree, base_sha, candidates[:count]) is None
            and run_suites(worktree, commands, rerun_command).green
        )

    first_red = first_red_prefix(len(candidates), prefix_is_green)
    if is_superseded is not None and (reason := is_superseded()) is not None:
        return CombinedResult(False, base_sha, numbers, reason, superseded=True)
    if first_red == 0:
        return CombinedResult(
            False,
            base_sha,
            numbers,
            "origin/main itself is red",
            base_red=True,
            output_tail=outcome.detail,
            failed_tests=outcome.failed_tests,
            first_error=outcome.first_error,
        )
    breaking = candidates[first_red - 1].number
    return CombinedResult(
        False,
        base_sha,
        numbers,
        f"adding PR #{breaking} turns the combined suites red",
        breaking_pr=breaking,
        output_tail=outcome.detail,
        failed_tests=outcome.failed_tests,
        first_error=outcome.first_error,
    )

