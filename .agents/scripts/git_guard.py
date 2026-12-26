#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import shlex
import sys
import traceback
from pathlib import Path

BYPASS_ENVIRONMENT_VARIABLE = "HOLON_GIT_GUARD_BYPASS"


def refuse_because_loading_failed(failure: Exception) -> None:
    if os.environ.get(BYPASS_ENVIRONMENT_VARIABLE):
        sys.exit(0)
    failing = getattr(failure, "filename", None) or traceback.extract_tb(failure.__traceback__)[-1].filename
    print(
        f"git-guard blocked this command: the guard cannot load, so it can judge nothing. Failing file: {failing}"
        f" ({type(failure).__name__}: {failure}). Repair it in your own editor or terminal (in Claude Code: a line"
        f" that starts with !), or the maintainer starts the agent with {BYPASS_ENVIRONMENT_VARIABLE}=1.",
        file=sys.stderr,
    )
    sys.exit(2)


try:
    from test_guard import refusal as whole_suite_refusal
    from git_guard_git import (
        FAST_FORWARD_SUBCOMMANDS,
        FLOW_BRANCH,
        FORCE_PUSH_CLUSTER,
        MAIN_WORKTREE,
        MUTATING_SUBCOMMANDS,
        OPTIONS_WITH_VALUE,
        STAGE_EVERYTHING,
        check_git_tokens,
        is_flow_worktree,
        resolve_directory,
    )
    from git_guard_main_worktree import (
        ASSIGNMENT,
        MAKE_DIRECTORY_OPTIONS,
        MEASURE_IN_MAIN_REFUSAL,
        PYTEST_PROGRAMS,
        PYTHON_OPTIONS_WITH_VALUE,
        PYTHON_PROGRAM,
        SHELL_COMMANDS,
        TIMEOUT_OPTIONS_WITH_VALUE,
        UV_DIRECTORY_OPTIONS,
        UV_OPTIONS_WITH_VALUE,
        UV_PROGRAMS,
        UV_SUBCOMMANDS_ALLOWED_IN_MAIN,
        WRAPPER_COMMANDS,
        _without_prefixes,
        command_after_options,
        inside_main_worktree,
        make_runs_in_main,
        option_values,
        positionals,
        pytest_runs_in_main,
        python_runs_in_main,
        runs_in_main,
        uv_option_names_main,
        uv_runs_in_main,
    )
    from git_guard_repl import check_repl_code, extract_repl_commands
except Exception as failure:
    if __name__ != "__main__" or sys.argv[1:2] != ["--hook"]:
        raise
    refuse_because_loading_failed(failure)

__all__ = [
    "ASSIGNMENT",
    "BYPASS_ENVIRONMENT_VARIABLE",
    "COMMAND_SUBSTITUTION",
    "FAST_FORWARD_SUBCOMMANDS",
    "FLOW_BRANCH",
    "FORCE_PUSH_CLUSTER",
    "HEREDOC_MARKER",
    "MAIN_WORKTREE",
    "MAKE_DIRECTORY_OPTIONS",
    "MEASURE_IN_MAIN_REFUSAL",
    "MUTATING_SUBCOMMANDS",
    "OPTIONS_WITH_VALUE",
    "PYTEST_PROGRAMS",
    "PYTHON_OPTIONS_WITH_VALUE",
    "PYTHON_PROGRAM",
    "SHELL_COMMANDS",
    "STAGE_EVERYTHING",
    "TIMEOUT_OPTIONS_WITH_VALUE",
    "UV_DIRECTORY_OPTIONS",
    "UV_OPTIONS_WITH_VALUE",
    "UV_PROGRAMS",
    "UV_SUBCOMMANDS_ALLOWED_IN_MAIN",
    "WRAPPER_COMMANDS",
    "check_command",
    "check_git_tokens",
    "check_repl_code",
    "command_after_options",
    "extract_repl_commands",
    "inside_main_worktree",
    "is_flow_worktree",
    "main",
    "make_runs_in_main",
    "option_values",
    "positionals",
    "pytest_runs_in_main",
    "python_runs_in_main",
    "resolve_directory",
    "run_hook",
    "run_session_env",
    "run_wrapper",
    "runs_in_main",
    "split_segments",
    "strip_heredoc_bodies",
    "tokenize",
    "uv_option_names_main",
    "uv_runs_in_main",
]


BIN_DIR = Path(__file__).resolve().parent.parent / "bin"
HEREDOC_MARKER = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
COMMAND_SUBSTITUTION = re.compile(r"\$\(([^()]*)\)|`([^`]*)`")


def strip_heredoc_bodies(text: str) -> str:
    kept: list[str] = []
    delimiter: str | None = None
    for line in text.replace("\\\n", " ").split("\n"):
        if delimiter is not None:
            if line.strip() == delimiter:
                delimiter = None
            continue
        kept.append(line)
        marker = HEREDOC_MARKER.search(line)
        if marker:
            delimiter = marker.group(2)
    return "\n".join(kept)


def split_segments(text: str) -> list[str]:
    segments: list[str] = []
    start = index = 0
    while index < len(text):
        if text[index] in ";&|\n()`":
            segments.append(text[start:index])
            start = index + 1
        index = _next_unit(text, index)
    segments.append(text[start:])
    return [segment.strip() for segment in segments if segment.strip()]


def _next_unit(text: str, index: int) -> int:
    if text[index] in "'\"":
        return _quote_end(text, index)
    if text[index] == "\\":
        return _escape_end(text, index)
    return index + 1


def _escape_end(text: str, index: int) -> int:
    return index + 2 if index + 1 < len(text) else index + 1


def _quote_end(text: str, index: int) -> int:
    quote = text[index]
    index += 1
    while index < len(text):
        if text[index] == quote:
            return index + 1
        index = _escape_end(text, index) if text[index] == "\\" and quote == '"' else index + 1
    return index


def tokenize(segment: str) -> list[str]:
    try:
        return shlex.split(segment)
    except ValueError:
        return segment.split()


def check_command(command: str, cwd: str) -> str | None:
    text = strip_heredoc_bodies(command)
    reason = _substitution_refusal(text, cwd)
    if reason:
        return reason
    directory = cwd
    for segment in split_segments(text):
        tokens = _without_prefixes(tokenize(segment))
        if not tokens:
            continue
        if runs_in_main(tokens, directory):
            return MEASURE_IN_MAIN_REFUSAL
        if reason := whole_suite_refusal(tokens, directory):
            return reason
        program = os.path.basename(tokens[0])
        if program in ("cd", "pushd") and len(tokens) > 1:
            directory = resolve_directory(directory, tokens[1])
            continue
        reason = _nested_refusal(program, tokens, directory)
        if reason:
            return reason
    return None


def _substitution_refusal(text: str, cwd: str) -> str | None:
    for match in COMMAND_SUBSTITUTION.finditer(text):
        reason = check_command(match.group(1) or match.group(2) or "", cwd)
        if reason:
            return reason
    return None


def _nested_refusal(program: str, tokens: list[str], directory: str) -> str | None:
    if program in SHELL_COMMANDS and "-c" in tokens[:-1]:
        return check_command(tokens[tokens.index("-c") + 1], directory)
    if program == "eval":
        return check_command(" ".join(tokens[1:]), directory)
    if program == "git":
        return check_git_tokens(tokens, directory)
    return None


def _hook_refusal(payload: object) -> str | None:
    if not isinstance(payload, dict):
        return None
    tool_name = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return None
    cwd = str(payload.get("cwd") or os.getcwd())
    if tool_name == "Bash":
        return check_command(str(tool_input.get("command") or ""), cwd)
    if tool_name == "REPL":
        code = str(tool_input.get("code") or tool_input.get("script") or tool_input.get("command") or "")
        return check_repl_code(code, cwd, check_command)
    return None


def run_hook() -> int:
    if os.environ.get(BYPASS_ENVIRONMENT_VARIABLE):
        return 0
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    reason = _hook_refusal(payload)
    if reason:
        print(f"git-guard blocked this command: {reason}", file=sys.stderr)
        return 2
    return 0


def run_session_env() -> int:
    env_file = os.environ.get("CLAUDE_ENV_FILE", "").strip()
    if not env_file:
        return 0
    line = f'export PATH={shlex.quote(str(BIN_DIR))}:"$PATH"'
    path = Path(env_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    if line in text.splitlines():
        return 0
    prefix = "\n" if text and not text.endswith("\n") else ""
    with path.open("a", encoding="utf-8") as handle:
        handle.write(f"{prefix}{line}\n")
    return 0


def run_wrapper(arguments: list[str]) -> int:
    if os.environ.get(BYPASS_ENVIRONMENT_VARIABLE):
        return 0
    reason = check_git_tokens(["git", *arguments], os.getcwd())
    if reason:
        print(f"git-guard blocked this command: {reason}", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--hook"]:
        return run_hook()
    if argv[:1] == ["--argv"]:
        return run_wrapper(argv[1:])
    if argv[:1] == ["--session-env"]:
        return run_session_env()
    print("usage: git_guard.py --hook | --argv <git arguments> | --session-env", file=sys.stderr)
    return 64


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
