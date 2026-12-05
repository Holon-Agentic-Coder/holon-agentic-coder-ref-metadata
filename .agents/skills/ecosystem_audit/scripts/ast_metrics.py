from __future__ import annotations

import ast
import io
import os
import tokenize
from pathlib import Path
from typing import Any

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

_BRANCH_NODES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.With,
    ast.AsyncWith,
    ast.ExceptHandler,
    ast.IfExp,
)

_NESTING_NODES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.With,
    ast.AsyncWith,
    ast.Try,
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


def _iter_function_body_nodes(root: ast.AST) -> list[ast.AST]:
    collected: list[ast.AST] = []
    stack = list(ast.iter_child_nodes(root))
    while stack:
        node = stack.pop()
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            continue
        collected.append(node)
        stack.extend(ast.iter_child_nodes(node))
    return collected


def compute_cyclomatic_complexity(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    complexity = 1
    match_case_type = getattr(ast, "match_case", None)
    for child in _iter_function_body_nodes(node):
        if isinstance(child, _BRANCH_NODES) or (match_case_type is not None and isinstance(child, match_case_type)):
            complexity += 1
        elif isinstance(child, ast.comprehension):
            complexity += 1 + len(child.ifs)
        elif isinstance(child, ast.BoolOp):
            complexity += max(0, len(child.values) - 1)
    return complexity


def compute_max_nesting(node: ast.AST, depth: int = 0) -> int:
    max_depth = depth
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            continue
        next_depth = depth + 1 if isinstance(child, _NESTING_NODES) else depth
        child_max = compute_max_nesting(child, next_depth)
        if child_max > max_depth:
            max_depth = child_max
    return max_depth


def is_shallow_passthrough_wrapper(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    body = list(node.body)
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        body = body[1:]
    if len(body) != 1:
        return False
    stmt = body[0]
    is_forwarding_return = isinstance(stmt, ast.Return) and isinstance(stmt.value, ast.Call)
    is_forwarding_expr = isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
    if not (is_forwarding_return or is_forwarding_expr):
        return False
    end_lineno = getattr(node, "end_lineno", node.lineno) or node.lineno
    return (end_lineno - node.lineno + 1) <= 4


def _exception_names(exc_type: ast.expr | None) -> set[str]:
    if exc_type is None:
        return set()
    if isinstance(exc_type, ast.Name):
        return {exc_type.id}
    if isinstance(exc_type, ast.Attribute):
        return {exc_type.attr}
    if isinstance(exc_type, ast.Tuple):
        names: set[str] = set()
        for elt in exc_type.elts:
            names.update(_exception_names(elt))
        return names
    return set()


def _is_direct_env_expr(node: ast.AST) -> bool:
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute):
        attr = node.value
        return isinstance(attr.value, ast.Name) and attr.value.id == "os" and attr.attr == "environ"
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        func = node.func
        if isinstance(func.value, ast.Name) and func.value.id == "os" and func.attr == "getenv":
            return True
        if (
            isinstance(func.value, ast.Attribute)
            and isinstance(func.value.value, ast.Name)
            and func.value.value.id == "os"
            and func.value.attr == "environ"
            and func.attr == "get"
        ):
            return True
    return False


def _is_sys_exit_call(node: ast.Call) -> bool:
    if isinstance(node.func, ast.Attribute):
        return isinstance(node.func.value, ast.Name) and node.func.value.id == "sys" and node.func.attr == "exit"
    return False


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


def _collect_imports(tree: ast.AST, relpath: str) -> set[str]:
    mod_name = module_name_for_path(relpath)
    pkg_parts = mod_name.split(".")[:-1]
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                if node.module:
                    imports.add(node.module)
                    for alias in node.names:
                        imports.add(f"{node.module}.{alias.name}")
            else:
                up = node.level - 1
                base = pkg_parts[: len(pkg_parts) - up] if up <= len(pkg_parts) else []
                if node.module:
                    base_mod = ".".join([*base, node.module]) if base else node.module
                    imports.add(base_mod)
                    for alias in node.names:
                        imports.add(f"{base_mod}.{alias.name}")
                elif base:
                    prefix = ".".join(base)
                    imports.add(prefix)
                    for alias in node.names:
                        imports.add(f"{prefix}.{alias.name}")
    return imports


def analyze_python_file(path: Path, relpath: str) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="replace")
    loc = len(text.splitlines())
    why_comments, other_prose_comments, noqa_comments = _scan_comments(text)
    result: dict[str, Any] = {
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
        "bare_except": 0,
        "broad_except": 0,
        "silent_except_pass": 0,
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
    try:
        tree = ast.parse(text, filename=relpath)
    except SyntaxError:
        result["syntax_error"] = True
        return result

    if ast.get_docstring(tree, clean=False) is not None:
        result["docstrings_module"] = 1

    raw_imports = _collect_imports(tree, relpath)
    result["imports"] = sorted(raw_imports)
    if any(imp == "unittest" or imp.startswith("unittest.") for imp in raw_imports):
        result["unittest_imports"] = 1

    top_functions: list[dict[str, Any]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            if ast.get_docstring(node, clean=False) is not None:
                result["docstrings_class"] += 1
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            result["functions"] += 1
            if node.returns is not None:
                result["return_typed"] += 1
            if node.name.startswith("test_"):
                result["test_functions"] += 1
            if ast.get_docstring(node, clean=False) is not None:
                result["docstrings_function"] += 1
            cc = compute_cyclomatic_complexity(node)
            nesting = compute_max_nesting(node)
            if cc > result["max_cc"]:
                result["max_cc"] = cc
            if nesting > result["max_nesting"]:
                result["max_nesting"] = nesting
            if is_shallow_passthrough_wrapper(node):
                result["shallow_wrappers"] += 1
            top_functions.append(
                {
                    "path": relpath,
                    "name": node.name,
                    "line": node.lineno,
                    "cc": cc,
                    "nesting": nesting,
                }
            )
        elif isinstance(node, ast.ExceptHandler):
            if node.type is None:
                result["bare_except"] += 1
            elif _exception_names(node.type) & {"Exception", "BaseException"}:
                result["broad_except"] += 1
            if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                result["silent_except_pass"] += 1
        elif isinstance(node, ast.Call):
            if _is_sys_exit_call(node):
                result["sys_exit_calls"] += 1
            if _is_direct_env_expr(node):
                result["direct_env_reads"] += 1
        elif isinstance(node, ast.Subscript) and _is_direct_env_expr(node):
            result["direct_env_reads"] += 1

    top_functions.sort(key=lambda item: (-item["cc"], item["path"], item["line"]))
    result["top_functions"] = top_functions[:10]
    return result


def module_name_for_path(relpath: str) -> str:
    parts = Path(relpath).with_suffix("").parts
    if "src" in parts:
        idx = parts.index("src")
        trimmed = parts[idx + 1 :]
        if trimmed:
            parts = trimmed
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts) if parts else Path(relpath).stem


def build_internal_import_graph(module_imports: dict[str, set[str]]) -> dict[str, set[str]]:
    known = set(module_imports)
    graph: dict[str, set[str]] = {mod: set() for mod in known}
    for mod, imports in module_imports.items():
        for imp in imports:
            if imp in known and imp != mod:
                graph[mod].add(imp)
                continue
            parts = imp.split(".")
            for i in range(len(parts) - 1, 0, -1):
                prefix = ".".join(parts[:i])
                if prefix in known and prefix != mod:
                    graph[mod].add(prefix)
                    break
    return graph


def detect_import_cycles(module_imports: dict[str, set[str]]) -> list[list[str]]:
    graph = build_internal_import_graph(module_imports)
    index_counter = 0
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    cycles: list[list[str]] = []

    def strongconnect(node: str) -> None:
        nonlocal index_counter
        indices[node] = index_counter
        lowlink[node] = index_counter
        index_counter += 1
        stack.append(node)
        on_stack.add(node)

        for neighbor in sorted(graph.get(node, ())):
            if neighbor not in indices:
                strongconnect(neighbor)
                if lowlink[neighbor] < lowlink[node]:
                    lowlink[node] = lowlink[neighbor]
            elif neighbor in on_stack and indices[neighbor] < lowlink[node]:
                lowlink[node] = indices[neighbor]

        if lowlink[node] == indices[node]:
            component: list[str] = []
            while True:
                member = stack.pop()
                on_stack.remove(member)
                component.append(member)
                if member == node:
                    break
            if len(component) >= 2:
                cycles.append(sorted(component))

    for mod in sorted(graph):
        if mod not in indices:
            strongconnect(mod)

    cycles.sort(key=lambda c: (len(c), c[0]))
    return cycles


def _with_ancestor_packages(modules: set[str]) -> set[str]:
    expanded: set[str] = set()
    for mod in modules:
        parts = mod.split(".")
        expanded.update(".".join(parts[:i]) for i in range(1, len(parts) + 1))
    return expanded


def _resolve_known_module(imported: str, known: set[str]) -> str | None:
    parts = imported.split(".")
    for i in range(len(parts), 0, -1):
        prefix = ".".join(parts[:i])
        if prefix in known:
            return prefix
    return None


def _direct_callees(caller: str, imports: set[str], known: set[str]) -> set[str]:
    callees: set[str] = set()
    for imported in imports:
        # why: from-imports also record the bare module; only the bound names show attribute vs submodule use
        if any(other.startswith(f"{imported}.") for other in imports):
            continue
        target = _resolve_known_module(imported, known)
        if target is not None and target != caller:
            callees.add(target)
    return callees


def compute_hub_and_dead_modules(
    src_imports: dict[str, set[str]],
    test_imports: dict[str, set[str]],
) -> tuple[list[dict[str, Any]], list[str]]:
    all_modules: dict[str, set[str]] = {**src_imports, **test_imports}
    known = set(all_modules)
    graph = build_internal_import_graph(all_modules)
    fan_in: dict[str, int] = {mod: 0 for mod in src_imports}
    used: set[str] = set()
    for caller, callees in graph.items():
        used.update(_with_ancestor_packages(callees) - {caller})
        for callee in _direct_callees(caller, all_modules[caller], known):
            if callee in fan_in:
                fan_in[callee] += 1

    hubs = [
        {"module": mod, "fan_in": count}
        for mod, count in sorted(fan_in.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
        if count > 0
    ]

    entrypoint_markers = {"__init__", "__main__", "main", "cli", "entrypoint", "scripts"}
    dead: list[str] = []
    for mod in sorted(fan_in):
        if mod in used:
            continue
        segments = set(mod.split("."))
        if segments & entrypoint_markers:
            continue
        dead.append(mod)
    return hubs, dead
