from __future__ import annotations

import ast
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from harness_shell import git_stdout

BACKTICKED_SPAN = re.compile(r"`([^`]+)`")
QUOTED_SPAN = re.compile(r"'([^'\n]{3,120})'")
CALL_NAME = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(")
SNAKE_IDENT = re.compile(r"\b([A-Za-z_][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+)\b")
CAMEL_IDENT = re.compile(r"\b([A-Z][a-z]+[A-Z][A-Za-z0-9]*)\b")
DOTTED_MODULE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+)\b")
FILE_EXTENSIONS = (".py", ".md", ".json", ".yml", ".yaml", ".txt", ".toml", ".cfg", ".sh", ".patch")
MIN_SYMBOL_LEN = 3


@dataclass
class RepoSnapshot:
    repo_dir: Path
    base_ref: str
    tracked: list[str]
    cache: dict[str, str] = field(default_factory=dict)

    def read(self, path: str) -> str:
        if path not in self.cache:
            self.cache[path] = git_stdout(self.repo_dir, "show", f"{self.base_ref}:{path}") or ""
        return self.cache[path]

    def grep_py(self, token: str) -> list[str]:
        listed = git_stdout(self.repo_dir, "grep", "-l", "-F", token, self.base_ref, "--", "*.py") or ""
        return [line.split(":", 1)[-1] for line in listed.splitlines() if line]


def load_snapshot(repo_dir: Path) -> RepoSnapshot | None:
    for ref in ("origin/main", "HEAD"):
        if git_stdout(repo_dir, "rev-parse", "--verify", f"{ref}^{{commit}}"):
            listed = git_stdout(repo_dir, "ls-tree", "-r", "--name-only", ref) or ""
            tracked = sorted(path for path in listed.splitlines() if path)
            return RepoSnapshot(repo_dir, ref, tracked)
    return None


def _entry_strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, Mapping):
        return [v for v in value.values() if isinstance(v, str) and v.strip()]
    if isinstance(value, list):
        found: list[str] = []
        for entry in value:
            found.extend(_entry_strings(entry))
        return found
    return []


def text_entries(intent: Mapping[str, object], keys: tuple[str, ...]) -> list[str]:
    found: list[str] = []
    for key in keys:
        found.extend(_entry_strings(intent.get(key)))
    return found


def _is_ignored_token(token: str, ignored: set[str]) -> bool:
    if len(token) < MIN_SYMBOL_LEN or token in ignored:
        return True
    return token.endswith(FILE_EXTENSIONS) or "/" in token or " " in token


def _add_token(tokens: list[str], seen: set[str], candidate: str, ignored: set[str]) -> None:
    clean = candidate.strip()
    if clean and clean not in seen and not _is_ignored_token(clean, ignored):
        seen.add(clean)
        tokens.append(clean)


def extract_tokens(texts: Iterable[str], scope: set[str]) -> list[str]:
    ignored = {PurePosixPath(path).name for path in scope}
    tokens: list[str] = []
    seen: set[str] = set()
    joined = "\n".join(texts)
    for pattern in (BACKTICKED_SPAN, QUOTED_SPAN):
        for span in pattern.findall(joined):
            _add_token(tokens, seen, span, ignored)
            for inner in (*CALL_NAME.findall(span), *DOTTED_MODULE.findall(span), *SNAKE_IDENT.findall(span)):
                _add_token(tokens, seen, inner, ignored)
    for pattern in (CALL_NAME, DOTTED_MODULE, SNAKE_IDENT, CAMEL_IDENT):
        for match in pattern.findall(joined):
            _add_token(tokens, seen, match, ignored)
    return tokens


def text_matches_token(text: str, token: str) -> bool:
    if not text or not token:
        return False
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", token):
        return bool(re.search(rf"\b{re.escape(token)}\b", text))
    if token in text:
        return True
    if "." in token and re.fullmatch(r"[A-Za-z_][\w.]*", token):
        pkg, leaf = token.rsplit(".", 1)
        return bool(re.search(rf"\bfrom\s+{re.escape(pkg)}\s+import\b[^;\n]*\b{re.escape(leaf)}\b", text))
    return False


def dotted_modules(scope: set[str]) -> set[str]:
    modules: set[str] = set()
    for path in scope:
        if not path.endswith(".py"):
            continue
        parts = list(PurePosixPath(path).with_suffix("").parts)
        if "src" in parts:
            parts = parts[len(parts) - parts[::-1].index("src") :]
        elif "tests" in parts:
            parts = parts[parts.index("tests") :]
        if parts and parts[-1] == "__init__":
            parts.pop()
        if parts:
            modules.add(".".join(parts))
    return modules


def _stmt_names(node: ast.stmt) -> list[str]:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return [node.name]
    if isinstance(node, ast.ClassDef):
        methods = [child.name for child in node.body if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))]
        return [node.name, *methods]
    if isinstance(node, ast.Assign):
        return [target.id for target in node.targets if isinstance(target, ast.Name)]
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return [node.target.id]
    return []


def defined_symbols(text: str) -> set[str]:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return set()
    names = {name for node in tree.body for name in _stmt_names(node)}
    return {name for name in names if len(name) >= 4 and not (name.startswith("__") and name.endswith("__"))}
