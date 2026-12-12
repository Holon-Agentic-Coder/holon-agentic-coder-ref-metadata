from __future__ import annotations

import ast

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


def exception_names(exc_type: ast.expr | None) -> set[str]:
    if exc_type is None:
        return set()
    if isinstance(exc_type, ast.Name):
        return {exc_type.id}
    if isinstance(exc_type, ast.Attribute):
        return {exc_type.attr}
    if isinstance(exc_type, ast.Tuple):
        names: set[str] = set()
        for elt in exc_type.elts:
            names.update(exception_names(elt))
        return names
    return set()


def is_direct_env_expr(node: ast.AST) -> bool:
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


def is_sys_exit_call(node: ast.Call) -> bool:
    if isinstance(node.func, ast.Attribute):
        return isinstance(node.func.value, ast.Name) and node.func.value.id == "sys" and node.func.attr == "exit"
    return False
