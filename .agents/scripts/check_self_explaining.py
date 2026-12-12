#!/usr/bin/env python3
from __future__ import annotations

import ast
import io
import re
import sys
import tokenize
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HARNESS_PYTHON_ROOTS = (".agents/", "tests/")
SKIPPED_DIRECTORIES = {"__pycache__", ".venv"}
REASON_PREFIX = "why:"
MACHINE_DIRECTIVE = re.compile(r"(?:noqa\b|type:\s*\S|pragma:|fmt:\s*(?:off|on|skip)\b)")
ENCODING_DECLARATION = re.compile(r"coding[:=]")
COMMENT_MARKER = re.compile(r"^#+\s*")
DOCSTRING_NODES = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
DOCSTRING_KINDS: dict[type[ast.AST], str] = {
    ast.Module: "module docstring",
    ast.ClassDef: "class docstring",
    ast.FunctionDef: "function docstring",
    ast.AsyncFunctionDef: "function docstring",
}
RULE = "self-explaining code: no docstrings and no prose comments; only '# why:' comments"


@dataclass(frozen=True)
class Finding:
    line: int
    kind: str
    text: str


def is_harness_python(relative_path: str) -> bool:
    parts = set(Path(relative_path).parts)
    return (
        relative_path.endswith(".py")
        and relative_path.startswith(HARNESS_PYTHON_ROOTS)
        and not parts & SKIPPED_DIRECTORIES
    )


def is_allowed_comment(comment: str, line: int) -> bool:
    if line == 1 and comment.startswith("#!"):
        return True
    if line <= 2 and ENCODING_DECLARATION.search(comment):
        return True
    body = COMMENT_MARKER.sub("", comment, count=1)
    return body.lower().startswith(REASON_PREFIX) or MACHINE_DIRECTIVE.match(body) is not None


def first_line(text: str) -> str:
    stripped = text.strip()
    return stripped.splitlines()[0] if stripped else ""


def docstring_findings(tree: ast.AST) -> list[Finding]:
    findings = []
    for node in ast.walk(tree):
        kind = DOCSTRING_KINDS.get(type(node))
        if kind is None or not isinstance(node, DOCSTRING_NODES) or not node.body:
            continue
        first = node.body[0]
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
            findings.append(Finding(first.lineno, kind, first_line(first.value.value)))
    return findings


def prose_comment_findings(text: str) -> list[Finding]:
    tokens = tokenize.generate_tokens(io.StringIO(text).readline)
    return [
        Finding(token.start[0], "prose comment", token.string)
        for token in tokens
        if token.type == tokenize.COMMENT and not is_allowed_comment(token.string, token.start[0])
    ]


def python_findings(text: str) -> list[Finding]:
    try:
        tree = ast.parse(text)
        comments = prose_comment_findings(text)
    except (SyntaxError, ValueError, tokenize.TokenError) as error:
        return [Finding(getattr(error, "lineno", None) or 1, "unparsable Python", str(error))]
    return sorted(docstring_findings(tree) + comments, key=lambda finding: finding.line)


def file_problems(relative_path: str, text: str) -> list[str]:
    return [f"{relative_path}:{finding.line}: {finding.kind}: {finding.text}" for finding in python_findings(text)]


def harness_python_files(root: Path) -> list[Path]:
    found = []
    for top in HARNESS_PYTHON_ROOTS:
        for path in sorted((root / top).rglob("*.py")):
            if is_harness_python(path.relative_to(root).as_posix()):
                found.append(path)
    return found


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
    if problems:
        print(f"{len(problems)} finding(s); {RULE}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
