#!/usr/bin/env python3
from __future__ import annotations

import contextlib
import dataclasses
import re
import shlex
from collections.abc import Callable, Generator, Sequence
from pathlib import Path
from typing import Any

import suite_lock
from combined_check_classify import CombinedResult, SuiteOutcome
from harness_shell import git

MAX_TEST_FILES = 20
SUITE_TIMEOUT_SECONDS = 3600.0
SLOT_WAIT_SECONDS = 600.0
TEST_RUNNER = re.compile(r"\brun (?:pytest|task test)\b")
TEST_FILE_NAME = re.compile(r"^(?:test_.+|.+_test)\.py$")
NOT_JUDGED_SUFFIXES = {".md", ".jsonl"}
UNMEASURABLE_MODULES = {"conftest.py", "__init__.py"}
STRESS_SUITE_STARTER = "test_workspace_survival_stress.py"

Runner = Callable[[Path, dict[str, str], Callable[[Sequence[str]], str]], SuiteOutcome]


class Unmeasurable(Exception):
    pass


def is_test_run(commands: dict[str, str]) -> bool:
    return any(TEST_RUNNER.search(command) for command in commands.values())


def is_test_file(relative: str) -> bool:
    path = Path(relative)
    folders = path.parts[:-1]
    return "tests" in folders and "e2e" not in folders and TEST_FILE_NAME.match(path.name) is not None


def _git_lines(worktree: Path, *arguments: str) -> list[str]:
    done = git(worktree, *arguments)
    if done.returncode != 0:
        raise Unmeasurable(f"git {arguments[0]} failed")
    return [line.strip() for line in done.stdout.splitlines() if line.strip()]


def shared_files(worktree: Path, base_sha: str, head_shas: Sequence[str]) -> list[set[str]]:
    touched, moved = [], []
    for head_sha in head_shas:
        fork = _git_lines(worktree, "merge-base", base_sha, head_sha)[0]
        for found, side in ((touched, head_sha), (moved, base_sha)):
            changed = _git_lines(worktree, "diff", "--no-renames", "--name-only", fork, side)
            found.append({path for path in changed if Path(path).suffix not in NOT_JUDGED_SUFFIXES})
    others = [set().union(moved[index], *touched[:index], *touched[index + 1 :]) for index in range(len(touched))]
    return [own & other for own, other in zip(touched, others, strict=True)]


def _module_stems(shared: set[str]) -> set[str]:
    stems = set()
    for relative in sorted(shared):
        path = Path(relative)
        if path.suffix != ".py" or path.name in UNMEASURABLE_MODULES:
            raise Unmeasurable(f"the effect of {relative} on the tests cannot be measured")
        stems.add(path.stem)
    return stems


def _test_files(worktree: Path) -> list[str]:
    return [path for path in _git_lines(worktree, "ls-files", "*.py") if is_test_file(path)]


def affected_tests(worktree: Path, shared: set[str]) -> list[str]:
    stems = _module_stems(shared)
    mentions = re.compile(r"\b(?:" + "|".join(map(re.escape, sorted(stems))) + r")\b")
    return [
        relative
        for relative in _test_files(worktree)
        if Path(relative).name != STRESS_SUITE_STARTER
        and (relative in shared or mentions.search((worktree / relative).read_text(encoding="utf-8", errors="ignore")))
    ]


def _selection(worktree: Path, base_sha: str, candidates: Sequence[Any]) -> list[str]:
    shared = shared_files(worktree, base_sha, [candidate.head_sha for candidate in candidates])
    if not any(shared):
        raise Unmeasurable("no file is touched by more than one side of the merge")
    alone = " ".join(f"#{candidate.number}" for candidate, own in zip(candidates, shared, strict=True) if not own)
    if alone:
        raise Unmeasurable(f"PR {alone} shares no file with the other PRs or main")
    selected: set[str] = set()
    for candidate, own in zip(candidates, shared, strict=True):
        tests = affected_tests(worktree, own)
        if not tests:
            raise Unmeasurable(f"no test file is affected by what PR #{candidate.number} shares")
        selected.update(tests)
    return sorted(selected)


def select(worktree: Path, base_sha: str, candidates: Sequence[Any]) -> tuple[list[str], str]:
    try:
        tests = _selection(worktree, base_sha, candidates)
    except (Unmeasurable, OSError) as error:
        return [], str(error)
    if len(tests) > MAX_TEST_FILES:
        return [], f"{len(tests)} test files are affected, above the limit of {MAX_TEST_FILES}"
    return tests, ""


def bounded(run_suites: Runner, tests: Sequence[str]) -> Runner:
    def run(worktree: Path, commands: dict[str, str], rerun_command: Callable[[Sequence[str]], str]) -> SuiteOutcome:
        present = shlex.join(test for test in tests if (worktree / test).is_file())
        if not present:
            return SuiteOutcome(True, ran=False)
        narrowed = {name: f"{command} {present}" for name, command in commands.items()}
        return run_suites(worktree, narrowed, rerun_command)

    return run


@contextlib.contextmanager
def test_slot(repo_dir: Path, needed: bool) -> Generator[bool]:
    if not needed:
        yield True
        return
    configured = suite_lock.SlotSettings.from_environment()
    settings = dataclasses.replace(configured, wait_seconds=min(configured.wait_seconds, SLOT_WAIT_SECONDS))
    with suite_lock.suite_slot(repo_dir, SUITE_TIMEOUT_SECONDS, settings) as held:
        yield held.slot is not None or settings.count <= 0


def not_run(base_sha: str, numbers: tuple[int, ...], reason: str) -> CombinedResult:
    return CombinedResult(False, base_sha, numbers, f"combined tests not run: {reason}", tests_not_run=reason)
