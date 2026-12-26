#!/usr/bin/env python3
from __future__ import annotations

import os
import re
import sys
import tomllib
from collections.abc import Mapping, Sequence
from pathlib import Path

from git_guard_main_worktree import (
    PYTEST_PROGRAMS,
    PYTHON_PROGRAM,
    TIMEOUT_OPTIONS_WITH_VALUE,
    UV_DIRECTORY_OPTIONS,
    UV_OPTIONS_WITH_VALUE,
    command_after_options,
    option_values,
)

TARGET_PROJECTS = {"holon-agentic-coder", "holon-coherence"}
FULL_SUITE_TASKS = {"test", "test-integration", "test-stress", "test-docker"}
MAX_WORKERS = 2
NICE_OPTIONS_WITH_VALUE = {"-n", "--adjustment"}
PYTEST_OPTIONS_WITH_VALUE = {
    "-c",
    "-k",
    "-m",
    "-n",
    "-o",
    "-p",
    "-r",
    "-W",
    "--basetemp",
    "--confcutdir",
    "--deselect",
    "--dist",
    "--ignore",
    "--ignore-glob",
    "--maxfail",
    "--numprocesses",
    "--override-ini",
    "--rootdir",
    "--tb",
    "--timeout",
}
WORKERS = re.compile(r"^(?:-n=?|--numprocesses=)(.+)$")
RIGHT_FORM = "nice -n 15 uv run pytest tests/<folder>/test_<name>.py (at most -n 2)"


def project_name(folder: Path) -> str:
    manifest = folder / "pyproject.toml"
    if not manifest.is_file():
        return ""
    try:
        return tomllib.loads(manifest.read_text(encoding="utf-8")).get("project", {}).get("name", "")
    except (tomllib.TOMLDecodeError, UnicodeDecodeError):
        return ""


def in_target_checkout(folder: str) -> bool:
    path = Path(os.path.normpath(folder))
    return any(project_name(candidate) in TARGET_PROJECTS for candidate in (path, *path.parents))


def worker_values(arguments: Sequence[str]) -> list[str]:
    spaced = option_values(list(arguments), {"-n", "--numprocesses"})
    attached = [match[1] for argument in arguments if (match := WORKERS.match(argument))]
    return spaced + attached


def too_many_workers(value: str) -> bool:
    return not value.isdigit() or int(value) > MAX_WORKERS


def names_tests(argument: str, cwd: str) -> bool:
    path = Path(os.path.normpath(os.path.join(cwd, argument.split("::", 1)[0])))
    if path.name.startswith("test_") and path.suffix == ".py":
        return True
    return "tests" in path.parts[:-1]


def named_targets(arguments: Sequence[str], cwd: str) -> list[str]:
    found, skip = [], False
    for argument in arguments:
        if skip or argument.startswith("-"):
            skip = not skip and argument in PYTEST_OPTIONS_WITH_VALUE
            continue
        if names_tests(argument, cwd):
            found.append(argument)
    return found


def pytest_problem(arguments: Sequence[str], cwd: str) -> str | None:
    if any(too_many_workers(value) for value in worker_values(arguments)):
        return f"pytest with -n auto or more than {MAX_WORKERS} workers"
    if not named_targets(arguments, cwd):
        return "pytest without a named test file or a folder below tests/"
    return None


def uv_command(arguments: list[str], cwd: str) -> tuple[list[str], str]:
    rest = command_after_options(arguments, UV_OPTIONS_WITH_VALUE)
    if rest[:1] != ["run"]:
        return [], cwd
    command = command_after_options(rest[1:], UV_OPTIONS_WITH_VALUE)
    options = arguments[: len(arguments) - len(command)]
    for directory in option_values(options, UV_DIRECTORY_OPTIONS):
        cwd = os.path.join(cwd, directory)
    return command, cwd


def unwrapped(program: str, arguments: list[str], cwd: str) -> tuple[list[str], str] | None:
    if program == "uv":
        return uv_command(arguments, cwd)
    if program == "nice":
        return command_after_options(arguments, NICE_OPTIONS_WITH_VALUE), cwd
    if program == "timeout":
        return command_after_options(arguments, TIMEOUT_OPTIONS_WITH_VALUE)[1:], cwd
    if PYTHON_PROGRAM.match(program) and arguments[:2] == ["-m", "pytest"]:
        return ["pytest", *arguments[2:]], cwd
    if "--" in arguments and any(argument.endswith("suite_lock.py") for argument in arguments):
        return arguments[arguments.index("--") + 1 :], cwd
    return None


def problem(tokens: Sequence[str], cwd: str) -> tuple[str, str] | None:
    if not tokens:
        return None
    program, arguments = os.path.basename(tokens[0]), list(tokens[1:])
    if (inner := unwrapped(program, arguments, cwd)) is not None:
        return problem(*inner)
    if program == "task" and FULL_SUITE_TASKS.intersection(arguments[:1]):
        return f"task {arguments[0]} runs a whole suite", cwd
    if program in PYTEST_PROGRAMS and (found := pytest_problem(arguments, cwd)):
        return found, cwd
    return None


def refusal(tokens: Sequence[str], cwd: str, environment: Mapping[str, str] | None = None) -> str | None:
    if (os.environ if environment is None else environment).get("CI"):
        return None
    found = problem(tokens, cwd)
    if found is None or not in_target_checkout(found[1]):
        return None
    return f"{found[0]}: only CI runs the whole suite of a target repository. Run the files you changed: {RIGHT_FORM}"


def main(argv: Sequence[str]) -> int:
    reason = refusal(argv, os.getcwd())
    if reason:
        print(f"test-guard blocked this command: {reason}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
