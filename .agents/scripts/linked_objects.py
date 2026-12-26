from __future__ import annotations

import os
from pathlib import Path

TARGET_REPOSITORIES = ("holon-agentic-coder", "holon-coherence")


def _has_a_second_link(path: str) -> bool:
    try:
        return os.lstat(path).st_nlink > 1
    except FileNotFoundError:
        return False


def count_linked_objects(repository: Path) -> int:
    linked = [
        path
        for directory, _, names in os.walk(repository / ".git" / "objects")
        for name in names
        if _has_a_second_link(path := os.path.join(directory, name))
    ]
    # why: git links a new object to its final name before it removes the temporary one, so only a lasting link counts
    return sum(_has_a_second_link(path) for path in linked)


def linked_repositories(root: Path) -> dict[str, int]:
    counts = {name: count_linked_objects(root / "apps" / name) for name in TARGET_REPOSITORIES}
    return {name: count for name, count in counts.items() if count}
