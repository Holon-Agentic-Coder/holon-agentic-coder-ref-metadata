#!/usr/bin/env python3
from __future__ import annotations

import argparse
import shutil
import stat
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

SOURCE_DIRECTORY = Path(__file__).resolve().parents[1] / "hooks"


def git_hooks_directory(repository: Path) -> Path:
    resolved = subprocess.run(
        ["git", "-C", str(repository), "rev-parse", "--path-format=absolute", "--git-path", "hooks"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    return Path(resolved)


def hook_problems(source_directory: Path, target_directory: Path) -> list[str]:
    if not source_directory.is_dir():
        return []
    problems: list[str] = []
    for source in sorted(source_directory.iterdir()):
        if not source.is_file():
            continue
        target = target_directory / source.name
        if not target.is_file():
            problems.append(f"{source.name}: hook not installed in {target_directory}; run install_git_hooks.py")
        elif target.read_bytes() != source.read_bytes():
            problems.append(f"{source.name}: installed hook differs from {source}; run install_git_hooks.py")
        elif not (target.stat().st_mode & stat.S_IXUSR):
            problems.append(f"{source.name}: installed hook is not executable; run install_git_hooks.py")
    return problems


def check_hooks_installed(repository: Path) -> list[str]:
    return hook_problems(repository / ".agents" / "hooks", git_hooks_directory(repository))


def install_hooks(source_directory: Path, target_directory: Path) -> list[str]:
    target_directory.mkdir(parents=True, exist_ok=True)
    changed = []
    for source in sorted(source_directory.iterdir()):
        if not source.is_file():
            continue
        target = target_directory / source.name
        if not target.is_file() or target.read_bytes() != source.read_bytes():
            shutil.copyfile(source, target)
            changed.append(source.name)
        target.chmod(target.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return changed


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install or verify repository git hooks from .agents/hooks.")
    parser.add_argument("--check", action="store_true", help="Exit 1 if any hook is missing, stale, or non-executable.")
    parser.add_argument("--repo", type=Path, default=SOURCE_DIRECTORY.parents[1])
    args = parser.parse_args(argv)
    repository = args.repo.resolve()
    source_directory = repository / ".agents" / "hooks"
    if not source_directory.is_dir():
        source_directory = SOURCE_DIRECTORY
    target_directory = git_hooks_directory(repository)
    if args.check:
        problems = hook_problems(source_directory, target_directory)
        for problem in problems:
            print(problem, file=sys.stderr)
        if not problems:
            print("hooks installed and up to date")
        return 1 if problems else 0
    changed = install_hooks(source_directory, target_directory)
    print(f"installed: {', '.join(changed)}" if changed else "hooks already up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
