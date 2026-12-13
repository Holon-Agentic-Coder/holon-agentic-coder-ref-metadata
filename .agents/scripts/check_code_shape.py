#!/usr/bin/env python3
from __future__ import annotations

import ast
import sys
from pathlib import Path

import harness_bootstrap
from ast_metrics import compute_cyclomatic_complexity, compute_max_nesting
from check_self_explaining import harness_python_files

ROOT = harness_bootstrap.ROOT

MAX_SOURCE_LINES = 350
MAX_TEST_LINES = 900
# why: run_holon_flow is being ported into holon-agentic-coder (bean 0887); what stays behind is a thin launcher
SIZE_EXEMPT = frozenset({".agents/skills/holon_flow/scripts/run_holon_flow.py"})
MAX_COMPLEXITY = 15
MAX_NESTING = 4
# why: run_holon_flow is being ported into holon-agentic-coder (bean 0887), so it is not refactored in place meanwhile
COMPLEXITY_EXEMPT = {".agents/skills/holon_flow/scripts/run_holon_flow.py": frozenset({"run_flow"})}
SHARED_SHELL_MODULE = ".agents/scripts/harness_shell.py"
SHARED_SHELL_HELPERS = frozenset(
    {
        "failure_text",
        "gh",
        "git",
        "git_checked",
        "git_stdout",
        "run",
        "run_captured",
        "run_cmd",
        "run_echoed",
        "stdout_or_raise",
        "utc_now",
        "utc_stamp",
    }
)
# why: combined_check.run is the combined-suite entry point its callers and tests name, not a subprocess helper
DOMAIN_NAMES_SHADOWING_HELPERS = {".agents/scripts/combined_check.py": frozenset({"run"})}
DUPLICATE_HELPER = "duplicate shell helper: import it from .agents/scripts/harness_shell.py instead of defining"
SILENT_HANDLER = "silent handler: 'except ...: pass' hides the failure; act on it or use contextlib.suppress"
# why: harness_bootstrap.py is the single allowed sys.path bootstrap for bare python3 entry points before uv sync
SYS_PATH_EXEMPT = frozenset({".agents/scripts/harness_bootstrap.py"})
SYS_PATH_HACK = "sys.path mutation: import from installed harness packages instead of mutating sys.path"


def _is_sys_path(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Attribute)
        and node.attr == "path"
        and isinstance(node.value, ast.Name)
        and node.value.id == "sys"
    )


def _is_sys_path_target(node: ast.AST) -> bool:
    return _is_sys_path(node) or (isinstance(node, ast.Subscript) and _is_sys_path(node.value))


def _sys_path_mutation_line(node: ast.AST) -> int | None:
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        if node.func.attr in {"insert", "append", "extend"} and _is_sys_path(node.func.value):
            return node.lineno
        return None
    if isinstance(node, ast.Assign) and any(_is_sys_path_target(target) for target in node.targets):
        return node.lineno
    if isinstance(node, ast.AugAssign) and _is_sys_path(node.target):
        return node.lineno
    return None


def sys_path_problems(relative_path: str, tree: ast.AST) -> list[str]:
    if relative_path in SYS_PATH_EXEMPT:
        return []
    return [
        f"{relative_path}:{line}: {SYS_PATH_HACK}"
        for node in ast.walk(tree)
        if (line := _sys_path_mutation_line(node)) is not None
    ]


def silent_handler_problems(relative_path: str, tree: ast.AST) -> list[str]:
    return [
        f"{relative_path}:{node.lineno}: {SILENT_HANDLER}"
        for node in ast.walk(tree)
        if isinstance(node, ast.ExceptHandler) and len(node.body) == 1 and isinstance(node.body[0], ast.Pass)
    ]


def duplicate_helper_problems(relative_path: str, tree: ast.Module) -> list[str]:
    if relative_path == SHARED_SHELL_MODULE or not relative_path.startswith(".agents/"):
        return []
    allowed = DOMAIN_NAMES_SHADOWING_HELPERS.get(relative_path, frozenset())
    return [
        f"{relative_path}:{node.lineno}: {DUPLICATE_HELPER} {node.name}"
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in SHARED_SHELL_HELPERS - allowed
    ]


def complexity_problems(relative_path: str, tree: ast.AST) -> list[str]:
    exempt = COMPLEXITY_EXEMPT.get(relative_path, frozenset())
    problems = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) or node.name in exempt:
            continue
        complexity, nesting = compute_cyclomatic_complexity(node), compute_max_nesting(node)
        if complexity > MAX_COMPLEXITY or nesting > MAX_NESTING:
            problems.append(
                f"{relative_path}:{node.lineno}: {node.name} has complexity {complexity} and nesting {nesting}; "
                f"limits are {MAX_COMPLEXITY} and {MAX_NESTING}"
            )
    return problems


def return_annotation_problems(relative_path: str, tree: ast.AST) -> list[str]:
    return [
        f"{relative_path}:{node.lineno}: {node.name} has no return annotation"
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.returns is None
    ]


def size_problems(relative_path: str, text: str) -> list[str]:
    limit = MAX_TEST_LINES if relative_path.startswith("tests/") else MAX_SOURCE_LINES
    lines = len(text.splitlines())
    if relative_path in SIZE_EXEMPT or lines <= limit:
        return []
    return [f"{relative_path}: {lines} lines; split it, the limit is {limit}"]


def file_problems(relative_path: str, text: str) -> list[str]:
    try:
        tree = ast.parse(text)
    except SyntaxError as error:
        return [f"{relative_path}:{error.lineno or 1}: unparsable Python: {error.msg}"]
    return (
        silent_handler_problems(relative_path, tree)
        + duplicate_helper_problems(relative_path, tree)
        + complexity_problems(relative_path, tree)
        + size_problems(relative_path, text)
        + return_annotation_problems(relative_path, tree)
        + sys_path_problems(relative_path, tree)
    )


def tree_problems(root: Path = ROOT) -> list[str]:
    problems = []
    for path in harness_python_files(root):
        problems += file_problems(path.relative_to(root).as_posix(), path.read_text(encoding="utf-8"))
    return problems


def main(argv: list[str] | None = None) -> int:
    root = Path(argv[0]).resolve() if argv else ROOT
    problems = tree_problems(root)
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
