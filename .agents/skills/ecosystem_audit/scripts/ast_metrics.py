from __future__ import annotations

import ast
import io
import os
import tokenize
from pathlib import Path
from typing import Any

from ast_metrics_except import is_unlogged_broad_handler
from ast_metrics_import_graph import build_internal_import_graph as build_internal_import_graph
from ast_metrics_import_graph import collect_imports, module_name_for_path
from ast_metrics_import_graph import compute_hub_and_dead_modules as compute_hub_and_dead_modules
from ast_metrics_import_graph import detect_import_cycles as detect_import_cycles
from ast_metrics_nodes import (
    compute_cyclomatic_complexity,
    compute_max_nesting,
    exception_names,
    is_direct_env_expr,
    is_shallow_passthrough_wrapper,
    is_sys_exit_call,
)

IGNORED_DIRS = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
        "build",
        "dist",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        "todo",
        ".subagent",
        ".tox",
        "htmlcov",
    }
)

TOOL_COMMENT_PREFIXES = (
    "#!",
    "# noqa",
    "# type:",
    "# pragma:",
    "# pyright:",
    "# fmt:",
    "# ruff:",
    "# isort:",
    "# pylint:",
    "# mypy:",
    "# -*-",
    "# coding:",
)


def _is_test_relpath(relpath: Path) -> bool:
    stem = relpath.stem
    if "tests" in relpath.parent.parts:
        return True
    return stem.startswith("test_") or stem.endswith("_test") or relpath.name == "conftest.py"


def discover_python_files(repo_root: Path) -> tuple[list[Path], list[Path]]:
    src_files: list[Path] = []
    test_files: list[Path] = []
    for current_root, dir_names, file_names in os.walk(repo_root):
        dir_names[:] = sorted(d for d in dir_names if d not in IGNORED_DIRS and not d.endswith(".egg-info"))
        root_path = Path(current_root)
        for file_name in sorted(file_names):
            if not file_name.endswith(".py"):
                continue
            full_path = root_path / file_name
            relpath = full_path.relative_to(repo_root)
            if _is_test_relpath(relpath):
                test_files.append(full_path)
            else:
                src_files.append(full_path)
    return src_files, test_files


def _scan_comments(text: str) -> tuple[int, int, int]:
    why_comments = 0
    other_prose = 0
    noqa_comments = 0
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, IndentationError):
        return 0, 0, 0
    for tok in tokens:
        if tok.type != tokenize.COMMENT:
            continue
        comment = tok.string.strip()
        lowered = comment.lower()
        if "# noqa" in lowered:
            noqa_comments += 1
        if lowered.startswith("# why:"):
            why_comments += 1
            continue
        if any(lowered.startswith(prefix) for prefix in TOOL_COMMENT_PREFIXES):
            continue
        if len(comment.lstrip("#").strip()) > 0:
            other_prose += 1
    return why_comments, other_prose, noqa_comments


def _empty_file_result(relpath: str, loc: int, text: str) -> dict[str, Any]:
    why_comments, other_prose_comments, noqa_comments = _scan_comments(text)
    return {
        "path": relpath,
        "module": module_name_for_path(relpath),
        "loc": loc,
        "syntax_error": False,
        "functions": 0,
        "return_typed": 0,
        "max_cc": 0,
        "max_nesting": 0,
        "top_functions": [],
        "shallow_wrappers": 0,
        "shallow_wrapper_items": [],
        "bare_except": 0,
        "broad_except": 0,
        "silent_except_pass": 0,
        "unlogged_broad_except": 0,
        "sys_exit_calls": 0,
        "direct_env_reads": 0,
        "docstrings_module": 0,
        "docstrings_class": 0,
        "docstrings_function": 0,
        "why_comments": why_comments,
        "other_prose_comments": other_prose_comments,
        "noqa_comments": noqa_comments,
        "unittest_imports": 0,
        "test_functions": 0,
        "imports": [],
    }


def _record_class(result: dict[str, Any], node: ast.ClassDef) -> None:
    if ast.get_docstring(node, clean=False) is not None:
        result["docstrings_class"] += 1


def _record_function(
    result: dict[str, Any], node: ast.FunctionDef | ast.AsyncFunctionDef, relpath: str
) -> dict[str, Any]:
    result["functions"] += 1
    if node.returns is not None:
        result["return_typed"] += 1
    if node.name.startswith("test_"):
        result["test_functions"] += 1
    if ast.get_docstring(node, clean=False) is not None:
        result["docstrings_function"] += 1
    cc = compute_cyclomatic_complexity(node)
    nesting = compute_max_nesting(node)
    result["max_cc"] = max(result["max_cc"], cc)
    result["max_nesting"] = max(result["max_nesting"], nesting)
    if is_shallow_passthrough_wrapper(node):
        result["shallow_wrappers"] += 1
        result["shallow_wrapper_items"].append({"path": relpath, "name": node.name, "line": node.lineno})
    return {"path": relpath, "name": node.name, "line": node.lineno, "cc": cc, "nesting": nesting}


def _record_except_handler(result: dict[str, Any], node: ast.ExceptHandler) -> None:
    if node.type is None:
        result["bare_except"] += 1
    elif exception_names(node.type) & {"Exception", "BaseException"}:
        result["broad_except"] += 1
    if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
        result["silent_except_pass"] += 1
    if is_unlogged_broad_handler(node):
        result["unlogged_broad_except"] += 1


def _record_call(result: dict[str, Any], node: ast.Call) -> None:
    if is_sys_exit_call(node):
        result["sys_exit_calls"] += 1
    if is_direct_env_expr(node):
        result["direct_env_reads"] += 1


def _record_node(result: dict[str, Any], node: ast.AST, relpath: str, top_functions: list[dict[str, Any]]) -> None:
    if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
        top_functions.append(_record_function(result, node, relpath))
        return
    if isinstance(node, ast.ClassDef):
        _record_class(result, node)
        return
    if isinstance(node, ast.ExceptHandler):
        _record_except_handler(result, node)
        return
    if isinstance(node, ast.Call):
        _record_call(result, node)
        return
    if isinstance(node, ast.Subscript) and is_direct_env_expr(node):
        result["direct_env_reads"] += 1


def analyze_python_file(path: Path, relpath: str) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="replace")
    result = _empty_file_result(relpath, len(text.splitlines()), text)
    try:
        tree = ast.parse(text, filename=relpath)
    except SyntaxError:
        result["syntax_error"] = True
        return result

    if ast.get_docstring(tree, clean=False) is not None:
        result["docstrings_module"] = 1

    raw_imports = collect_imports(tree, relpath)
    result["imports"] = sorted(raw_imports)
    if any(imp == "unittest" or imp.startswith("unittest.") for imp in raw_imports):
        result["unittest_imports"] = 1

    top_functions: list[dict[str, Any]] = []
    for node in ast.walk(tree):
        _record_node(result, node, relpath, top_functions)

    top_functions.sort(key=lambda item: (-item["cc"], item["path"], item["line"]))
    result["top_functions"] = top_functions[:10]
    return result
