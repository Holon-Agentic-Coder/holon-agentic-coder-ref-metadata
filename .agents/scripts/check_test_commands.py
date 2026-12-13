#!/usr/bin/env python3
from __future__ import annotations

import ast
import re
import sys
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIPPED_DIRS = {"__pycache__", ".venv", ".git"}
FENCE_TOGGLE = re.compile(r"^\s*```")
YAML_RUN_PREFIX = re.compile(r"^(?:-\s+)?run:\s*")
SEGMENT_SPLIT = re.compile(r"\s*(?:&&|\|\||;|\|)\s*")
PYTHONPATH_RE = re.compile(r"\bPYTHONPATH\s*=|\bexport\s+PYTHONPATH\b")
UNITTEST_RE = re.compile(r"\bunittest\b")
BARE_PYTEST_RE = re.compile(r"^(?:env\s+(?:\S+=\S+\s+)*)?(?:(?:python3?|py)\s+-m\s+)?(?:pytest|py\.test)(?:\s|$)")
UV_RUN_RE = re.compile(r"^(?:env\s+(?:\S+=\S+\s+)*)?uv\s+run\b")
RULE = "tests-only-via-uv-run-pytest: use 'uv run pytest'; never bare pytest, unittest, or PYTHONPATH"


def _is_skipped(path: Path, root: Path) -> bool:
    return bool(set(path.relative_to(root).parts) & SKIPPED_DIRS)


def command_segment_problems(segment: str) -> list[str]:
    stripped = segment.strip()
    if not stripped or stripped.startswith("#"):
        return []
    problems: list[str] = []
    if PYTHONPATH_RE.search(stripped):
        problems.append(f"PYTHONPATH override in command: {stripped}")
    if UNITTEST_RE.search(stripped):
        problems.append(f"unittest usage in command: {stripped}")
    if BARE_PYTEST_RE.match(stripped) and not UV_RUN_RE.match(stripped):
        problems.append(f"bare pytest without 'uv run': {stripped}")
    return problems


def command_line_problems(line: str, *, strip_yaml_run: bool = False) -> list[str]:
    stripped = line.strip()
    if strip_yaml_run:
        stripped = YAML_RUN_PREFIX.sub("", stripped)
    if not stripped or stripped.startswith("#"):
        return []
    problems: list[str] = []
    for segment in SEGMENT_SPLIT.split(stripped):
        problems.extend(command_segment_problems(segment))
    return problems


def python_problems(relative_path: str, text: str) -> list[str]:
    try:
        tree = ast.parse(text)
    except SyntaxError as error:
        return [f"{relative_path}:{error.lineno or 1}: unparsable Python: {error.msg}"]
    problems: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "unittest" or alias.name.startswith("unittest."):
                    problems.append(f"{relative_path}:{node.lineno}: forbidden import '{alias.name}'")
        elif (
            isinstance(node, ast.ImportFrom)
            and node.module
            and (node.module == "unittest" or node.module.startswith("unittest."))
        ):
            problems.append(f"{relative_path}:{node.lineno}: forbidden import from '{node.module}'")
    return problems


def markdown_problems(relative_path: str, text: str) -> list[str]:
    problems: list[str] = []
    in_fence = False
    for lineno, line in enumerate(text.splitlines(), 1):
        if FENCE_TOGGLE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            for item in command_line_problems(line):
                problems.append(f"{relative_path}:{lineno}: {item}")
    return problems


def script_text_problems(relative_path: str, text: str, *, strip_yaml_run: bool = False) -> list[str]:
    problems: list[str] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for item in command_line_problems(line, strip_yaml_run=strip_yaml_run):
            problems.append(f"{relative_path}:{lineno}: {item}")
    return problems


def file_problems(relative_path: str, text: str) -> list[str]:
    if relative_path.endswith(".py") and relative_path.startswith((".agents/", "tests/")):
        return python_problems(relative_path, text)
    if relative_path.endswith(".md") and (
        relative_path in ("AGENTS.md", "README.md")
        or (relative_path.startswith(".agents/") and not relative_path.startswith(".agents/ledger/"))
    ):
        return markdown_problems(relative_path, text)
    if relative_path.endswith(".sh") and relative_path.startswith(".agents/"):
        return script_text_problems(relative_path, text)
    if relative_path.endswith((".yml", ".yaml")) and relative_path.startswith(".github/workflows/"):
        return script_text_problems(relative_path, text, strip_yaml_run=True)
    return []


def _candidate_paths(root: Path) -> list[Path]:
    candidates: list[Path] = []
    for name in ("AGENTS.md", "README.md"):
        if (root / name).is_file():
            candidates.append(root / name)
    for base, patterns in (
        (root / ".agents", ("*.py", "*.sh", "*.md")),
        (root / "tests", ("*.py",)),
        (root / ".github" / "workflows", ("*.yml", "*.yaml")),
    ):
        if not base.is_dir():
            continue
        for pattern in patterns:
            candidates.extend(base.rglob(pattern))
    return sorted({p for p in candidates if p.is_file() and not _is_skipped(p, root)})


def tree_problems(root: Path = ROOT) -> list[str]:
    problems: list[str] = []
    for path in _candidate_paths(root):
        rel = path.relative_to(root).as_posix()
        problems.extend(file_problems(rel, path.read_text(encoding="utf-8")))
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    root = Path(argv[0]).resolve() if argv else ROOT
    problems = tree_problems(root)
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        print(f"{len(problems)} finding(s); {RULE}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
