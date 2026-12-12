from __future__ import annotations

import ast
import re
from dataclasses import dataclass

from prototype_imports import Binding, ModuleIndex, module_of

DOTTED_TARGET = re.compile(r"([A-Za-z_][\w.]*)\.([A-Za-z_]\w*)")


@dataclass(frozen=True)
class Reference:
    name: str
    line: int


@dataclass(frozen=True)
class Caller:
    bound: dict[str, Binding]
    defining: str
    names: frozenset[str]
    index: ModuleIndex

    @property
    def imports_defining(self) -> bool:
        return any(binding.module_path == self.defining for binding in self.bound.values())

    def binds_name(self, local: str) -> str | None:
        binding = self.bound.get(local)
        if binding is None or binding.module_path != self.defining or binding.name not in self.names:
            return None
        return binding.name

    def resolves(self, node: ast.expr) -> bool:
        return module_of(node, self.bound) == self.defining


def is_dunder(name: str) -> bool:
    return name.startswith("__") and name.endswith("__")


def called_name(func: ast.expr) -> str:
    if isinstance(func, ast.Name):
        return func.id
    return func.attr if isinstance(func, ast.Attribute) else ""


def top_level_names(tree: ast.Module | None) -> set[str]:
    found: set[str] = set()
    for node in tree.body if tree else []:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            found.add(node.name)
        elif isinstance(node, ast.Assign):
            found.update(target.id for target in node.targets if isinstance(target, ast.Name))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            found.add(node.target.id)
    return {name for name in found if not is_dunder(name)}


def removed_names(base: ast.Module | None, post: ast.Module | None) -> set[str]:
    return top_level_names(base) - top_level_names(post)


def _import_references(node: ast.ImportFrom, caller: Caller) -> list[str]:
    return [
        alias.name
        for alias in node.names
        if alias.name in caller.names and caller.binds_name(alias.asname or alias.name) == alias.name
    ]


def _call_references(node: ast.Call, caller: Caller) -> list[str]:
    found = []
    if caller.imports_defining and called_name(node.func) in caller.names:
        found.append(called_name(node.func))
    if len(node.args) > 1 and caller.resolves(node.args[0]):
        literal = node.args[1]
        if isinstance(literal, ast.Constant) and literal.value in caller.names:
            found.append(str(literal.value))
    return found


def _target_string_references(value: str, caller: Caller) -> list[str]:
    match = DOTTED_TARGET.fullmatch(value)
    if match is None or match.group(2) not in caller.names:
        return []
    return [match.group(2)] if caller.index.resolve(match.group(1)) == caller.defining else []


def _node_references(node: ast.AST, caller: Caller) -> list[str]:
    if isinstance(node, ast.ImportFrom):
        return _import_references(node, caller)
    if isinstance(node, ast.Attribute) and node.attr in caller.names and caller.resolves(node.value):
        return [node.attr]
    if isinstance(node, ast.Name) and (name := caller.binds_name(node.id)):
        return [name]
    if isinstance(node, ast.Call):
        return _call_references(node, caller)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return _target_string_references(node.value, caller)
    return []


def references(tree: ast.Module, caller: Caller) -> set[Reference]:
    return {
        Reference(name, node.lineno)
        for node in ast.walk(tree)
        if isinstance(node, (ast.stmt, ast.expr))
        for name in _node_references(node, caller)
    }
