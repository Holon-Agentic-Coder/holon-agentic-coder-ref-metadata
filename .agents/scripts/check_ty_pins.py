#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tomllib
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
HARNESS = "harness"
TARGET_COMMON_DIRS = {
    "holon-agentic-coder": ROOT / "apps" / "holon-agentic-coder" / ".git",
    "holon-coherence": ROOT / "apps" / "holon-coherence" / ".git",
}
TOOL = "ty"
MAIN_PYPROJECT = "origin/main:pyproject.toml"
FETCH_MAIN = ("fetch", "--quiet", "--no-write-fetch-head", "origin", "+refs/heads/main:refs/remotes/origin/main")
REQUIREMENT = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*([^;]*)")
EXACT_PIN = re.compile(r"^==\s*([0-9][0-9A-Za-z.!+-]*)$")

Reader = Callable[[str], str]


class UnreadablePyproject(RuntimeError):
    pass


def normalised_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def requirement_strings(pyproject: Mapping[str, Any]) -> Iterator[str]:
    project = pyproject.get("project", {})
    groups = [
        *pyproject.get("dependency-groups", {}).values(),
        *project.get("optional-dependencies", {}).values(),
        pyproject.get("tool", {}).get("uv", {}).get("dev-dependencies", []),
    ]
    for group in groups:
        yield from (item for item in group if isinstance(item, str))


def ty_specifiers(pyproject_text: str) -> list[str]:
    specifiers = []
    for requirement in requirement_strings(tomllib.loads(pyproject_text)):
        if (match := REQUIREMENT.match(requirement)) and normalised_name(match.group(1)) == TOOL:
            specifiers.append(re.sub(r"\s+", "", match.group(2)))
    return specifiers


def git_output(common_dir: Path, *arguments: str) -> str:
    try:
        return subprocess.run(
            ["git", "-C", str(common_dir), *arguments], check=True, capture_output=True, text=True
        ).stdout
    except (subprocess.CalledProcessError, OSError) as error:
        detail = getattr(error, "stderr", "") or str(error)
        raise UnreadablePyproject(f"git {arguments[0]} in {common_dir} failed: {detail.strip()}") from error


def read_target_main(common_dir: Path) -> str:
    git_output(common_dir, *FETCH_MAIN)
    return git_output(common_dir, "show", MAIN_PYPROJECT)


def read_pyproject(repo: str) -> str:
    if repo == HARNESS:
        return (ROOT / "pyproject.toml").read_text()
    return read_target_main(TARGET_COMMON_DIRS[repo])


def collect_specifiers(repos: list[str], read: Reader) -> tuple[dict[str, list[str]], list[str]]:
    specifiers: dict[str, list[str]] = {}
    problems: list[str] = []
    for repo in repos:
        try:
            specifiers[repo] = ty_specifiers(read(repo))
        except (UnreadablePyproject, OSError, tomllib.TOMLDecodeError) as error:
            problems.append(f"TY PIN UNREADABLE: {repo}: {error}")
    return specifiers, problems


def exact_versions(specifiers: Mapping[str, list[str]]) -> tuple[dict[str, str], list[str]]:
    versions: dict[str, str] = {}
    problems: list[str] = []
    for repo, found in specifiers.items():
        if len(found) > 1:
            problems.append(f"TY PIN AMBIGUOUS: {repo} pins {TOOL} {len(found)} times: {', '.join(found)}")
        elif found and (match := EXACT_PIN.match(found[0])):
            versions[repo] = match.group(1)
        elif found:
            problems.append(f"TY PIN NOT EXACT: {repo} pins {TOOL}{found[0] or ' with no version'}; use '=='")
    return versions, problems


def drift_problems(versions: Mapping[str, str]) -> list[str]:
    if len(set(versions.values())) <= 1:
        return []
    listed = ", ".join(f"{repo} {TOOL}=={version}" for repo, version in versions.items())
    return [f"TY PINS DIFFER: {listed}"]


def report(repos: list[str], read: Reader) -> tuple[list[str], list[str]]:
    specifiers, problems = collect_specifiers(repos, read)
    versions, pin_problems = exact_versions(specifiers)
    problems += pin_problems + drift_problems(versions)
    notes = [f"TY NOT YET ADOPTED: {repo}" for repo, found in specifiers.items() if not found]
    notes += [f"TY PIN OK: {repo} {TOOL}=={version}" for repo, version in versions.items() if not problems]
    return notes, problems


def main(argv: list[str] | None = None, read: Reader = read_pyproject) -> int:
    parser = argparse.ArgumentParser(description="Fail when the harness and target repos pin different ty versions.")
    parser.add_argument(
        "--repo",
        action="append",
        choices=[HARNESS, *TARGET_COMMON_DIRS],
        help="repo to compare (repeatable; default: the harness and both targets' origin/main).",
    )
    args = parser.parse_args(argv)
    notes, problems = report(args.repo or [HARNESS, *TARGET_COMMON_DIRS], read)
    for line in notes + problems:
        print(line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
