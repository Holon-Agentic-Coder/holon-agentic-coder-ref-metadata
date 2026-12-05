#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
MAIN_WORKTREES = ("apps/holon-agentic-coder/main", "apps/holon-coherence/main")
ALLOWED_UNTRACKED = {"?? todo/"}
TOOL_STATE_NAMES = {
    ".venv",
    "venv",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".hypothesis",
    ".tox",
    ".nox",
    ".coverage",
    "htmlcov",
    "node_modules",
    "build",
    "dist",
}
TOOL_STATE_SUFFIXES = (".egg-info",)
BASELINE_NAME = "holon-main-tool-state.json"


def git(worktree: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "--no-optional-locks", "-C", str(worktree), *arguments],
        capture_output=True,
        text=True,
        check=False,
    )


def is_tool_state(entry: str) -> bool:
    name = Path(entry).name
    return name in TOOL_STATE_NAMES or name.endswith(TOOL_STATE_SUFFIXES)


def ignored_tool_entries(worktree: Path) -> list[str]:
    lines = git(worktree, "status", "--porcelain", "--ignored").stdout.splitlines()
    entries = [line[3:].rstrip("/") for line in lines if line.startswith("!! ")]
    return sorted(entry for entry in entries if is_tool_state(entry))


def fingerprint(path: Path) -> list[int]:
    stats = [path.lstat()]
    if path.is_dir() and not path.is_symlink():
        for directory, subdirectories, files in os.walk(path):
            stats.extend(os.lstat(os.path.join(directory, name)) for name in [*subdirectories, *files])
    return [len(stats), max(stat.st_mtime_ns for stat in stats), sum(stat.st_size for stat in stats)]


def tool_state(worktree: Path) -> dict[str, list[int]]:
    return {entry: fingerprint(worktree / entry) for entry in ignored_tool_entries(worktree)}


def baseline_path(worktree: Path) -> Path:
    return Path(git(worktree, "rev-parse", "--absolute-git-dir").stdout.strip()) / BASELINE_NAME


def record_baseline(path: Path, state: dict[str, list[int]]) -> None:
    staging = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    staging.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")
    staging.replace(path)


def check_tool_state(worktree: Path, accept: bool = False) -> list[str]:
    current = tool_state(worktree)
    path = baseline_path(worktree)
    if accept or not path.exists():
        record_baseline(path, current)
        return []
    try:
        recorded = json.loads(path.read_text())
    except (OSError, ValueError):
        return [f"{worktree}: tool state baseline {path} is unreadable; inspect, then rerun with --accept-tool-state"]
    if not isinstance(recorded, dict):
        return [f"{worktree}: tool state baseline {path} is malformed; inspect, then rerun with --accept-tool-state"]
    violations = [
        f"{worktree}: ignored tool state {'created' if entry not in recorded else 'changed'}: {entry}"
        for entry, state in current.items()
        if recorded.get(entry) != state
    ]
    if not violations:
        record_baseline(path, current)
    return violations


def check_worktree(worktree: Path, accept_tool_state: bool = False) -> list[str]:
    if not worktree.is_dir():
        return [f"{worktree}: missing"]
    violations: list[str] = []
    branch = git(worktree, "symbolic-ref", "--short", "-q", "HEAD").stdout.strip()
    if branch != "main":
        violations.append(f"{worktree}: on {branch or 'a detached HEAD'}, not main")
    dirty = [
        line for line in git(worktree, "status", "--porcelain").stdout.splitlines() if line not in ALLOWED_UNTRACKED
    ]
    violations.extend(f"{worktree}: not clean: {line}" for line in dirty)
    if git(worktree, "merge-base", "--is-ancestor", "HEAD", "origin/main").returncode != 0:
        violations.append(f"{worktree}: HEAD is not an ancestor of, or equal to, origin/main")
    violations.extend(check_tool_state(worktree, accept_tool_state))
    return violations


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="check_main_worktrees.py")
    parser.add_argument("root", nargs="?", type=Path, default=REPOSITORY_ROOT)
    parser.add_argument("--accept-tool-state", action="store_true")
    return parser


def main(argv: list[str]) -> int:
    args = build_parser().parse_args(argv)
    violations = [
        violation
        for relative in MAIN_WORKTREES
        for violation in check_worktree(args.root / relative, args.accept_tool_state)
    ]
    for violation in violations:
        print(violation, file=sys.stderr)
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
