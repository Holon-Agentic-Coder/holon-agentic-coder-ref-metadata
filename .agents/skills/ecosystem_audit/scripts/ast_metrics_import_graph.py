from __future__ import annotations

import ast
from pathlib import Path
from typing import Any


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


def _module_with_members(module: str, aliases: list[ast.alias]) -> set[str]:
    return {module, *(f"{module}.{alias.name}" for alias in aliases)}


def _relative_import_base(node: ast.ImportFrom, pkg_parts: list[str]) -> str | None:
    up = node.level - 1
    base = pkg_parts[: len(pkg_parts) - up] if up <= len(pkg_parts) else []
    if node.module:
        return ".".join([*base, node.module]) if base else node.module
    if base:
        return ".".join(base)
    return None


def _import_from_names(node: ast.ImportFrom, pkg_parts: list[str]) -> set[str]:
    base = node.module if node.level == 0 else _relative_import_base(node, pkg_parts)
    if not base:
        return set()
    return _module_with_members(base, node.names)


def _package_parts(relpath: str, mod_name: str) -> list[str]:
    if Path(relpath).stem == "__init__":
        return [] if mod_name == "__init__" else mod_name.split(".")
    return mod_name.split(".")[:-1]


def collect_imports(tree: ast.AST, relpath: str) -> set[str]:
    mod_name = module_name_for_path(relpath)
    pkg_parts = _package_parts(relpath, mod_name)
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.update(_import_from_names(node, pkg_parts))
    return imports


def build_internal_import_graph(module_imports: dict[str, set[str]]) -> dict[str, set[str]]:
    known = set(module_imports)
    graph: dict[str, set[str]] = {mod: set() for mod in known}
    for mod, imports in module_imports.items():
        for target in _direct_callees(mod, imports, known):
            graph[mod].add(target)
            parts = target.split(".")
            for i in range(len(parts) - 1, 0, -1):
                ancestor = ".".join(parts[:i])
                # why: importing a submodule from outside its package executes that package's __init__.py first
                if ancestor in known and ancestor != mod and not mod.startswith(f"{ancestor}."):
                    graph[mod].add(ancestor)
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
