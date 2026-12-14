#!/usr/bin/env python3
from __future__ import annotations

import re
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TypedDict

from harness_shell import utc_now as utc_now

STRICT_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
SKEW = timedelta(minutes=5)
MAX_BEFORE_WRITE = timedelta(hours=24)
STRICT_FROM = datetime(2026, 11, 26, tzinfo=UTC)
STAMP_HELPER = "run 'uv run python .agents/scripts/stamp.py' instead of typing times"


class LineTimes(TypedDict):
    times: list[datetime] | None
    introduced: datetime | None


BeanEntry = tuple[Path, str, LineTimes | None]


def parse_strict(value: object) -> datetime | None:
    if not isinstance(value, str) or not STRICT_UTC.match(value):
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    except ValueError:
        return None


def parse_lenient(value: object) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def stamp_problems(
    label: str,
    value: object,
    now: datetime,
    written_at: datetime | None = None,
    strict: bool = True,
    introduced_at: datetime | None = None,
    late_write_exempt: bool = False,
) -> list[str]:
    parsed = parse_strict(value)
    if parsed is None:
        if strict:
            return [f"{label}: {value!r} is not strict UTC YYYY-MM-DDTHH:MM:SSZ ({STAMP_HELPER})"]
        parsed = parse_lenient(value)
        if parsed is None:
            return [f"{label}: {value!r} is not a timestamp ({STAMP_HELPER})"]
    problems = []
    if parsed > now + SKEW:
        problems.append(f"{label}: {value} is in the future (now {now:%Y-%m-%dT%H:%M:%SZ}; {STAMP_HELPER})")
    if written_at is not None and strict:
        if parsed > written_at + SKEW:
            problems.append(
                f"{label}: {value} is after the commit that wrote it ({written_at:%Y-%m-%dT%H:%M:%SZ}; {STAMP_HELPER})"
            )
        elif written_at == introduced_at and parsed < written_at - MAX_BEFORE_WRITE and not late_write_exempt:
            problems.append(
                f"{label}: {value} is over 24h before the commit that wrote it "
                f"({written_at:%Y-%m-%dT%H:%M:%SZ}; {STAMP_HELPER})"
            )
    return problems


def is_shallow(repo: Path | str) -> bool:
    out = subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=repo, capture_output=True, text=True)
    return out.stdout.strip() == "true"


def blame_times(repo: Path | str, rel_path: str, rev: str | None = None) -> list[datetime] | None:
    cmd = ["git", "blame", "--line-porcelain"] + ([rev] if rev else []) + ["--", rel_path]
    out = subprocess.run(cmd, cwd=repo, capture_output=True, text=True)
    if out.returncode != 0:
        return None
    return [
        datetime.fromtimestamp(int(line.split()[1]), UTC)
        for line in out.stdout.splitlines()
        if line.startswith("committer-time ")
    ]


def merged_commits(repo: Path | str) -> set[str]:
    out = subprocess.run(["git", "rev-list", "origin/main"], cwd=repo, capture_output=True, text=True)
    return set(out.stdout.split()) if out.returncode == 0 else set()


def commit_times(repo: Path | str) -> tuple[dict[str, datetime], dict[str, datetime], set[str]]:
    out = subprocess.run(
        ["git", "log", "--name-only", "--format=@%H %ct"], cwd=repo, capture_output=True, text=True
    ).stdout
    merged = merged_commits(repo)
    latest: dict[str, datetime] = {}
    first: dict[str, datetime] = {}
    introduced_merged: set[str] = set()
    current: datetime
    for line in out.splitlines():
        if line.startswith("@"):
            sha, stamp = line[1:].split()
            current, current_merged = datetime.fromtimestamp(int(stamp), UTC), sha in merged
        elif line.strip():
            latest.setdefault(line, current)
            first[line] = current
            introduced_merged.discard(line)
            if current_merged:
                introduced_merged.add(line)
    return latest, first, introduced_merged


def repo_root_of(path: Path | str) -> Path:
    return Path(path).resolve().parents[1]
