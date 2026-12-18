from __future__ import annotations

import ast

VISIBLE_CALL_NAMES = frozenset(
    {"debug", "info", "warning", "error", "exception", "critical", "log", "warn", "print_exc"}
)


def _own_body_nodes(handler: ast.ExceptHandler) -> list[ast.AST]:
    nodes: list[ast.AST] = []

    def descend(node: ast.AST) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ExceptHandler):
                continue
            nodes.append(child)
            descend(child)

    for statement in handler.body:
        nodes.append(statement)
        descend(statement)
    return nodes


def _is_broad_exception_type(expr: ast.expr | None) -> bool:
    if expr is None:
        return False
    if isinstance(expr, ast.Name):
        return expr.id == "Exception"
    if isinstance(expr, ast.Attribute):
        return expr.attr == "Exception" and isinstance(expr.value, ast.Name) and expr.value.id == "builtins"
    if isinstance(expr, ast.Tuple):
        return any(_is_broad_exception_type(elt) for elt in expr.elts)
    return False


def _called_name(call: ast.Call) -> str | None:
    func = call.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return None


def _handler_body_is_visible(handler: ast.ExceptHandler) -> bool:
    nodes = _own_body_nodes(handler)
    if any(isinstance(node, ast.Raise) for node in nodes):
        return True
    if any(isinstance(node, ast.Call) and _called_name(node) in VISIBLE_CALL_NAMES for node in nodes):
        return True
    if handler.name is None:
        return False
    return any(isinstance(node, ast.Name) and node.id == handler.name for node in nodes)


def is_unlogged_broad_handler(handler: ast.ExceptHandler) -> bool:
    return _is_broad_exception_type(handler.type) and not _handler_body_is_visible(handler)
