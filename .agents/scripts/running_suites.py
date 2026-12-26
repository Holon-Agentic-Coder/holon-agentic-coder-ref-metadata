from __future__ import annotations

import os
import subprocess
from collections.abc import Callable
from dataclasses import dataclass

import test_guard
from git_guard_main_worktree import PYTEST_PROGRAMS, PYTHON_PROGRAM

OWNER_CHARS = 120


@dataclass(frozen=True)
class RunningSuite:
    pid: str
    folder: str
    owner: str
    problem: str

    def text(self) -> str:
        return f"pid {self.pid} in {self.folder}: {self.problem}; started by {self.owner}"


def pytest_arguments(command: str) -> list[str] | None:
    tokens = command.split()
    if not tokens:
        return None
    if os.path.basename(tokens[0]) in PYTEST_PROGRAMS:
        return tokens[1:]
    if not PYTHON_PROGRAM.match(os.path.basename(tokens[0]).lower()):
        return None
    if tokens[1:3] == ["-m", "pytest"]:
        return tokens[3:]
    if len(tokens) > 1 and os.path.basename(tokens[1]) in PYTEST_PROGRAMS:
        return tokens[2:]
    return None


def process_table() -> str:
    command = ["ps", "-axo", "pid=,ppid=,command="]
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout


def working_folder(pid: str) -> str:
    command = ["lsof", "-a", "-p", pid, "-d", "cwd", "-Fn"]
    listed = subprocess.run(command, capture_output=True, text=True, check=False).stdout
    return next((line[1:] for line in listed.splitlines() if line.startswith("n")), "")


def running_suites(table: str, folder_of: Callable[[str], str] = working_folder) -> list[RunningSuite]:
    rows = [parts for line in table.splitlines() if len(parts := line.split(None, 2)) == 3]
    commands = {pid: command for pid, _, command in rows}
    found = []
    for pid, parent, command in rows:
        arguments = pytest_arguments(command)
        if arguments is None:
            continue
        folder = folder_of(pid)
        if not folder or not test_guard.in_target_checkout(folder):
            continue
        if problem := test_guard.pytest_problem(arguments, folder):
            owner = f"pid {parent} ({commands.get(parent, 'gone')[:OWNER_CHARS]})"
            found.append(RunningSuite(pid, folder, owner, problem))
    return found
