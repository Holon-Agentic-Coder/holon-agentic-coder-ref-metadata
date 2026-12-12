from __future__ import annotations

import ast
import copy
import io
import re
import tokenize
from dataclasses import dataclass

from harness_shell import git_stdout
from prototype_imports import Binding, ModuleIndex, bindings, module_of, parsed, referenced_modules
from prototype_patch import Prototype
from prototype_references import Caller, Reference, called_name, is_dunder, references, removed_names

TYPE_IGNORE = re.compile(r"#\s*type:\s*ignore")
LITERAL_NAME_CALLS = frozenset({"getattr", "setattr", "hasattr", "delattr"})


@dataclass(frozen=True)
class Finding:
    check: str
    target: str
    where: str
    detail: str
    source: str = ""


@dataclass
class ChangedModule:
    path: str
    tree: ast.Module
    added: set[int]
    bound: dict[str, Binding]


def is_private(name: str) -> bool:
    return name.startswith("_") and not (name.startswith("__") and name.endswith("__"))


def changed_modules(prototype: Prototype, index: ModuleIndex) -> list[ChangedModule]:
    found = []
    for path, change in sorted(prototype.changes.items()):
        tree = parsed(prototype.post_text(path)) if path.endswith(".py") and not change.deleted else None
        if tree is not None:
            found.append(ChangedModule(path, tree, change.added_lines(), bindings(tree, path, index)))
    return found


def _outside(target: str | None, module: ChangedModule, scope: set[str]) -> bool:
    return target is not None and target != module.path and target not in scope


def private_name_findings(modules: list[ChangedModule], scope: set[str]) -> list[Finding]:
    found: list[Finding] = []
    for module in modules:
        for node in _added_nodes(module):
            found.extend(
                Finding("private-names", target, f"{module.path}:{node.lineno}", name)
                for target, name in _private_uses(node, module.bound)
                if _outside(target, module, scope)
            )
    return found


def _added_nodes(module: ChangedModule) -> list[ast.stmt | ast.expr]:
    return [
        node for node in ast.walk(module.tree) if isinstance(node, (ast.stmt, ast.expr)) and node.lineno in module.added
    ]


def _private_uses(node: ast.AST, bound: dict[str, Binding]) -> list[tuple[str, str]]:
    if isinstance(node, ast.ImportFrom):
        local_names = [(alias.asname or alias.name, alias.name) for alias in node.names if is_private(alias.name)]
        return [(bound[local].module_path, name) for local, name in local_names if local in bound]
    if isinstance(node, ast.Attribute) and is_private(node.attr):
        target = module_of(node.value, bound)
        return [(target, f"{ast.unparse(node.value)}.{node.attr}")] if target else []
    return []


def _dodge_name(node: ast.AST) -> str | None:
    if not isinstance(node, ast.Call):
        return None
    called = called_name(node.func)
    if called == "cast" or (called == "vars" and isinstance(node.func, ast.Name)):
        return called
    literal_name = len(node.args) > 1 and isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str)
    return called if called in LITERAL_NAME_CALLS and literal_name else None


def _type_ignore_lines(text: str, added: set[int]) -> set[int]:
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, SyntaxError):
        return set()
    return {
        token.start[0]
        for token in tokens
        if token.type == tokenize.COMMENT and token.start[0] in added and TYPE_IGNORE.search(token.string)
    }


def _innermost_statement(tree: ast.Module, line: int) -> ast.stmt | None:
    covering = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.stmt) and node.lineno <= line <= (node.end_lineno or node.lineno)
    ]
    return max(covering, key=lambda node: node.lineno, default=None)


def dodge_findings(modules: list[ChangedModule], scope: set[str], texts: dict[str, str]) -> list[Finding]:
    found = []
    for module in modules:
        dodges: list[tuple[int, str, ast.AST]] = [
            (node.lineno, f"{name}(...)", node) for node in _added_nodes(module) if (name := _dodge_name(node))
        ]
        for line in sorted(_type_ignore_lines(texts[module.path], module.added)):
            statement = _innermost_statement(module.tree, line)
            if statement is not None:
                dodges.append((line, "# type: ignore", statement))
        for line, kind, node in dodges:
            for target in sorted(referenced_modules(node, module.bound)):
                if _outside(target, module, scope):
                    found.append(Finding("type-checker-dodges", target, f"{module.path}:{line}", kind))
    return found


class _TypingStripper(ast.NodeTransformer):
    def visit_arg(self, node: ast.arg) -> ast.arg:
        node.annotation = None
        return node

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.FunctionDef:
        node.returns = None
        self.generic_visit(node)
        return node

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AsyncFunctionDef:
        node.returns = None
        self.generic_visit(node)
        return node

    def visit_AnnAssign(self, node: ast.AnnAssign) -> ast.AST:
        if node.value is None:
            return ast.Pass()
        return self.visit(ast.Assign(targets=[node.target], value=node.value, lineno=node.lineno))

    def visit_Call(self, node: ast.Call) -> ast.AST:
        if _dodge_name(node) == "cast" and len(node.args) == 2:
            return self.visit(node.args[1])
        self.generic_visit(node)
        return node


def _functions(body: list[ast.stmt], prefix: str = "") -> dict[str, ast.AST]:
    return {f"{prefix}{node.name}": node for node in body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}


def definitions(tree: ast.Module | None) -> dict[str, ast.AST]:
    body = tree.body if tree else []
    found = _functions(body)
    for node in body:
        if isinstance(node, ast.ClassDef):
            found.update(_functions(node.body, f"{node.name}."))
    return found


def _behaviour(node: ast.AST) -> str:
    return ast.dump(_TypingStripper().visit(copy.deepcopy(node)), include_attributes=False)


def _references(node: ast.AST) -> set[str]:
    return {
        child.id if isinstance(child, ast.Name) else child.attr
        for child in ast.walk(node)
        if isinstance(child, (ast.Name, ast.Attribute))
    }


def changed_helpers(base_text: str, post_text: str) -> set[str]:
    before = definitions(parsed(base_text))
    after = definitions(parsed(post_text))
    changed = {
        name for name, node in before.items() if name not in after or _behaviour(node) != _behaviour(after[name])
    }
    short = {name.rsplit(".", 1)[-1] for name in changed}
    growing = True
    while growing:
        callers = {
            name.rsplit(".", 1)[-1] for name, node in after.items() if name in before and _references(node) & short
        }
        growing = not callers <= short
        short |= callers
    return {name for name in short if not is_dunder(name)}


def _candidate_files(prototype: Prototype, names: set[str]) -> list[str]:
    pattern = "(" + "|".join(re.escape(name) for name in sorted(names)) + ")"
    listed = git_stdout(prototype.repo, "grep", "-l", "-w", "-E", pattern, prototype.base, "--", "*.py") or ""
    return [line.split(":", 1)[-1] for line in listed.splitlines()]


def _referenced_names(prototype: Prototype, path: str) -> tuple[set[str], set[str]]:
    if not path.endswith(".py") or prototype.changes[path].new_file:
        return set(), set()
    base_text, post_text = prototype.base_text(path), prototype.post_text(path)
    removed = removed_names(parsed(base_text), parsed(post_text))
    return changed_helpers(base_text, post_text) - removed, removed


def _finding(caller: str, reference: Reference, path: str, removed: set[str]) -> Finding:
    if reference.name in removed:
        return Finding(
            "references", caller, f"{caller}:{reference.line}", f"{reference.name} (moved or removed from {path})", path
        )
    return Finding("callers", caller, f"{caller}:{reference.line}", f"{reference.name} (changed in {path})", path)


def caller_findings(prototype: Prototype, scope: set[str]) -> list[Finding]:
    index = ModuleIndex(prototype.tracked)
    found: list[Finding] = []
    for path in sorted(prototype.changes):
        changed, removed = _referenced_names(prototype, path)
        names = changed | removed
        if not names:
            continue
        for caller in _candidate_files(prototype, names):
            tree = parsed(prototype.base_text(caller))
            if tree is None or caller == path or caller in scope or caller in prototype.changes:
                continue
            target = Caller(bindings(tree, caller, index), path, frozenset(names), index)
            found.extend(
                _finding(caller, reference, path, removed)
                for reference in sorted(references(tree, target), key=lambda item: (item.line, item.name))
            )
    return found
