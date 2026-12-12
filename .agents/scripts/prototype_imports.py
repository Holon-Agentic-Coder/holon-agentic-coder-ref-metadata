from __future__ import annotations

import ast
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import PurePosixPath


@dataclass(frozen=True)
class Binding:
    module_path: str
    name: str | None


def module_key(path: str) -> str:
    return path.removesuffix(".py").removesuffix("/__init__")


class ModuleIndex:
    def __init__(self, files: Iterable[str]) -> None:
        self.files = {path for path in files if path.endswith(".py")}
        self.by_tail: dict[str, list[str]] = {}
        for path in self.files:
            self.by_tail.setdefault(module_key(path).rsplit("/", 1)[-1], []).append(path)

    def resolve(self, dotted: str) -> str | None:
        relative = dotted.replace(".", "/")
        candidates = [
            path
            for path in self.by_tail.get(relative.rsplit("/", 1)[-1], [])
            if module_key(path) == relative or module_key(path).endswith("/" + relative)
        ]
        return min(candidates, key=lambda path: (len(path), path)) if candidates else None

    def resolve_relative(self, importer: str, level: int, module: str | None) -> str | None:
        package = PurePosixPath(importer).parent
        for _ in range(level - 1):
            package = package.parent
        relative = str(package / module.replace(".", "/")) if module else str(package)
        for candidate in (f"{relative}.py", f"{relative}/__init__.py"):
            if candidate in self.files:
                return candidate
        return None


def _from_import_bindings(node: ast.ImportFrom, importer: str, index: ModuleIndex) -> dict[str, Binding]:
    found: dict[str, Binding] = {}
    for alias in node.names:
        local = alias.asname or alias.name
        if node.level:
            source = index.resolve_relative(importer, node.level, node.module)
            submodule = index.resolve_relative(
                importer, node.level, f"{node.module}.{alias.name}" if node.module else alias.name
            )
        else:
            source = index.resolve(node.module or "")
            submodule = index.resolve(f"{node.module}.{alias.name}")
        if submodule:
            found[local] = Binding(submodule, None)
        elif source:
            found[local] = Binding(source, alias.name)
    return found


def _import_bindings(node: ast.Import, index: ModuleIndex) -> dict[str, Binding]:
    resolved = {alias.asname or alias.name: index.resolve(alias.name) for alias in node.names}
    return {local: Binding(path, None) for local, path in resolved.items() if path}


def bindings(tree: ast.AST, importer: str, index: ModuleIndex) -> dict[str, Binding]:
    found: dict[str, Binding] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            found.update(_from_import_bindings(node, importer, index))
        elif isinstance(node, ast.Import):
            found.update(_import_bindings(node, index))
    return found


def dotted_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = dotted_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else None
    return None


def module_of(node: ast.AST, bound: dict[str, Binding]) -> str | None:
    dotted = dotted_name(node)
    if dotted is None:
        return None
    binding = bound.get(dotted)
    return binding.module_path if binding is not None and binding.name is None else None


def referenced_modules(node: ast.AST, bound: dict[str, Binding]) -> set[str]:
    return {
        bound[child.id].module_path for child in ast.walk(node) if isinstance(child, ast.Name) and child.id in bound
    }


def imported_paths(tree: ast.AST, importer: str, index: ModuleIndex) -> set[str]:
    return {binding.module_path for binding in bindings(tree, importer, index).values()} - {importer}


def parsed(text: str) -> ast.Module | None:
    try:
        return ast.parse(text)
    except SyntaxError:
        return None
