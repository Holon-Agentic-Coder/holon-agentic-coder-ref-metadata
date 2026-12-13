#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import staged_validation  # noqa: E402


def commits_in_range(repo: Path, revision_range: str) -> list[str]:
    done = staged_validation.git_output(repo, "rev-list", "--no-merges", "--reverse", revision_range)
    if done.returncode != 0:
        raise ValueError(done.stderr.strip() or f"invalid revision range: {revision_range}")
    return [line for line in done.stdout.splitlines() if line]


def commit_time(repo: Path, rev: str) -> datetime:
    done = staged_validation.git_output(repo, "show", "-s", "--format=%ct", rev)
    if done.returncode != 0:
        raise ValueError(done.stderr.strip() or f"unknown commit: {rev}")
    return datetime.fromtimestamp(int(done.stdout.strip()), UTC)


def replay_range(repo: Path, revision_range: str) -> list[str]:
    problems: list[str] = []
    for rev in commits_in_range(repo, revision_range):
        now = commit_time(repo, rev)
        for problem in staged_validation.commit_problems(repo, rev, now):
            problems.append(f"{rev[:12]}: {problem}")
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Replay staged validators over every commit in a git range.")
    parser.add_argument("--range", dest="revision_range", required=True)
    parser.add_argument("--repo", type=Path, default=None)
    args = parser.parse_args(argv)
    repo = args.repo or Path(staged_validation.git_output(Path.cwd(), "rev-parse", "--show-toplevel").stdout.strip())
    try:
        problems = replay_range(repo, args.revision_range)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
