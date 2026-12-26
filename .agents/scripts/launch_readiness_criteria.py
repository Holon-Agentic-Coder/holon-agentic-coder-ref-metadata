from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path

COMMAND = re.compile(r"`[^`\n]*(?:\S \S|--\w)[^`\n]*`|(?<![\w-])--[a-z][\w-]+|\b(?:uv run|holon [a-z][\w-]+)\b")
PATH = re.compile(r"[\w.~-]*/[\w./*-]*(?:\.\w+|/)(?!\w)|\b[\w-]+\.(?:py|md|json|jsonl|toml|ya?ml|sh|ts|txt|lock)\b")
TEST = re.compile(r"\btest(?:s|ed)?\b|\btest_\w+", re.IGNORECASE)
FAILURE_CASE = re.compile(
    r"\b(?:fail\w*|refus\w*|reject\w*|errors?|invalid|missing|halts?|halted|denie[sd]|raises?|warns?|warning|"
    r"non-zero|timeouts?|times out|exits? [1-9]\d*)\b",
    re.IGNORECASE,
)


def vague_criteria(intent: Mapping[str, object]) -> list[str]:
    criteria = intent.get("acceptance_criteria")
    if not isinstance(criteria, list):
        return []
    markers = (COMMAND, PATH, TEST, FAILURE_CASE)
    return [str(item) for item in criteria if not any(marker.search(str(item)) for marker in markers)]


def criteria_warnings(intent: Mapping[str, object]) -> list[str]:
    return [
        f"Warning (acceptance-criteria): names no command, path, test or failure case: {item}"
        for item in vague_criteria(intent)
    ]


def print_new_launch_criteria_warnings(
    intent: Mapping[str, object] | None, from_stage: str | None, repo_dir: Path | None
) -> None:
    if intent is None or from_stage is not None:
        return
    slug = str(intent.get("slug") or "")
    if slug and repo_dir is not None and (repo_dir.parent / f"flow-{slug}").is_dir():
        return
    for line in criteria_warnings(intent):
        print(line)
