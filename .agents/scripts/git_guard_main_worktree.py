from __future__ import annotations

import os
import re

from git_guard_git import MAIN_WORKTREE, resolve_directory

ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
WRAPPER_COMMANDS = {"sudo", "env", "command", "time", "nohup", "exec", "builtin"}
SHELL_COMMANDS = {"bash", "sh", "zsh"}
PYTHON_PROGRAM = re.compile(r"^python(?:\d+(?:\.\d+)*)?$")
PYTEST_PROGRAMS = {"pytest", "py.test"}
UV_PROGRAMS = {"uv", "uvx"}
UV_DIRECTORY_OPTIONS = {"--project", "--directory"}
UV_OPTIONS_WITH_VALUE = UV_DIRECTORY_OPTIONS | {
    "-p",
    "--python",
    "--with",
    "--with-editable",
    "--with-requirements",
    "--extra",
    "--group",
    "--only-group",
    "--no-group",
    "--package",
    "--env-file",
    "--config-file",
    "--cache-dir",
    "--index",
    "--default-index",
    "--color",
    "--script",
}
UV_SUBCOMMANDS_ALLOWED_IN_MAIN = {"tool", "cache", "self", "version", "help", "python"}
PYTHON_OPTIONS_WITH_VALUE = {"-W", "-X", "--check-hash-based-pycs"}
MAKE_DIRECTORY_OPTIONS = {"-C", "--directory", "-f", "--file", "--makefile"}
TIMEOUT_OPTIONS_WITH_VALUE = {"-k", "--kill-after", "-s", "--signal"}
MEASURE_IN_MAIN_REFUSAL = (
    "a main worktree is never built, run or measured in: measure in a throwaway detached worktree "
    "(git -C apps/<repo>/main worktree add --detach ../measure-<name> origin/main), run the command there, "
    "then remove that worktree"
)


def inside_main_worktree(base: str, target: str) -> bool:
    return bool(MAIN_WORKTREE.search(resolve_directory(base, target) + "/"))


def option_values(arguments: list[str], options: set[str]) -> list[str]:
    values = []
    for index, argument in enumerate(arguments):
        if argument in options and index + 1 < len(arguments):
            values.append(arguments[index + 1])
        else:
            values += [argument[len(option) + 1 :] for option in options if argument.startswith(option + "=")]
    return values


def positionals(arguments: list[str], options_with_value: set[str]) -> list[str]:
    found: list[str] = []
    index = 0
    while index < len(arguments):
        argument = arguments[index]
        if argument == "--":
            return found + arguments[index + 1 :]
        if argument.startswith("-"):
            index += 2 if argument in options_with_value else 1
            continue
        found.append(argument)
        index += 1
    return found


def command_after_options(arguments: list[str], options_with_value: set[str]) -> list[str]:
    index = 0
    while index < len(arguments) and arguments[index].startswith("-"):
        if arguments[index] == "--":
            return arguments[index + 1 :]
        index += 2 if arguments[index] in options_with_value else 1
    return arguments[index:]


def uv_option_names_main(options: list[str], cwd: str) -> bool:
    values = option_values(options, UV_DIRECTORY_OPTIONS | {"--script"})
    return any(inside_main_worktree(cwd, value) for value in values)


def uv_runs_in_main(arguments: list[str], cwd: str) -> bool:
    rest = command_after_options(arguments, UV_OPTIONS_WITH_VALUE)
    if uv_option_names_main(arguments[: len(arguments) - len(rest)], cwd):
        return True
    if not rest or rest[0] in UV_SUBCOMMANDS_ALLOWED_IN_MAIN:
        return False
    if inside_main_worktree(cwd, "."):
        return True
    if rest[0] != "run":
        return uv_option_names_main(rest[1:], cwd)
    run_arguments = rest[1:]
    command = command_after_options(run_arguments, UV_OPTIONS_WITH_VALUE)
    if uv_option_names_main(run_arguments[: len(run_arguments) - len(command)], cwd):
        return True
    return runs_in_main(command, cwd)


def python_runs_in_main(arguments: list[str], cwd: str) -> bool:
    if inside_main_worktree(cwd, "."):
        return True
    index = 0
    while index < len(arguments) and arguments[index].startswith("-"):
        option = arguments[index]
        if option == "-c" or option == "-":
            return False
        if option == "-m":
            module = arguments[index + 1 : index + 2]
            return module == ["pytest"] and runs_in_main(["pytest", *arguments[index + 2 :]], cwd)
        index += 2 if option in PYTHON_OPTIONS_WITH_VALUE else 1
    return index < len(arguments) and inside_main_worktree(cwd, arguments[index])


def pytest_runs_in_main(arguments: list[str], cwd: str) -> bool:
    if inside_main_worktree(cwd, "."):
        return True
    paths = [argument.split("=", 1)[-1].split("::", 1)[0] for argument in arguments]
    return any(inside_main_worktree(cwd, path) for path in paths if path and not path.startswith("-"))


def make_runs_in_main(arguments: list[str], cwd: str) -> bool:
    if inside_main_worktree(cwd, "."):
        return True
    attached = [argument[2:] for argument in arguments if argument.startswith("-C") and len(argument) > 2]
    directories = option_values(arguments, MAKE_DIRECTORY_OPTIONS) + attached
    return any(inside_main_worktree(cwd, directory) for directory in directories)


def runs_in_main(tokens: list[str], cwd: str) -> bool:
    tokens = _without_prefixes(tokens)
    if not tokens:
        return False
    program = os.path.basename(tokens[0])
    arguments = tokens[1:]
    if "/" in tokens[0] and inside_main_worktree(cwd, tokens[0]):
        return True
    if program == "timeout":
        return runs_in_main(positionals(arguments, TIMEOUT_OPTIONS_WITH_VALUE)[1:], cwd)
    if program in UV_PROGRAMS:
        return uv_runs_in_main(arguments, cwd)
    if PYTHON_PROGRAM.match(program):
        return python_runs_in_main(arguments, cwd)
    if program in PYTEST_PROGRAMS:
        return pytest_runs_in_main(arguments, cwd)
    if program == "make":
        return make_runs_in_main(arguments, cwd)
    if program in SHELL_COMMANDS and "-c" not in arguments:
        script = positionals(arguments, {"-o", "-O"})[:1]
        return bool(script) and inside_main_worktree(cwd, script[0])
    return False


def _without_prefixes(tokens: list[str]) -> list[str]:
    while tokens and (ASSIGNMENT.match(tokens[0]) or tokens[0] in WRAPPER_COMMANDS):
        tokens = tokens[1:]
    return tokens
