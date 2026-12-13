from __future__ import annotations

import fnmatch
import re
from collections.abc import Iterable

GENERATED_PREFIXES = ("plans/", "executions/", "holon-knowledge/")
NEW_FILE_SUFFIX = re.compile(r"\s*\([^)]*\)\s*$")
TOUCH_SET_HEADING = re.compile(r"^#+\s*touch set\s*$", re.IGNORECASE)
BULLET = re.compile(r"^\s*[-*+]\s+(?P<body>.+)$")
BACKTICKED = re.compile(r"^`([^`]+)`")
BOLD = re.compile(r"^\*\*([^*]+)\*\*")
GLOB_CHARACTERS = frozenset("*?[")


def generated(path: str) -> bool:
    return any(path == prefix.rstrip("/") or path.startswith(prefix) for prefix in GENERATED_PREFIXES)


def clean_path(entry: str) -> str:
    path = NEW_FILE_SUFFIX.sub("", entry.strip().strip("`").strip())
    return path.removeprefix("./")


def kept(paths: Iterable[str]) -> set[str]:
    cleaned = (clean_path(path) for path in paths if isinstance(path, str))
    return {path for path in cleaned if path and not generated(path)}


def intent_files(intent: dict) -> set[str]:
    entries: list[str] = []
    for key in ("scope", "touch_set"):
        value = intent.get(key)
        if isinstance(value, list):
            entries.extend(value)
    return kept(entries)


def parse_touch_set(markdown: str) -> set[str]:
    paths: list[str] = []
    inside = fenced = False
    for line in markdown.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if line.startswith("#"):
            inside = bool(TOUCH_SET_HEADING.match(line.strip()))
            continue
        bullet = BULLET.match(line) if inside else None
        if bullet:
            path = bullet_path(bullet.group("body").strip())
            if path:
                paths.append(path)
    return kept(paths)


def bullet_path(body: str) -> str | None:
    marked = BACKTICKED.match(body) or BOLD.match(body)
    candidate = (marked.group(1) if marked else body.split()[0]).strip("`*").rstrip(":,")
    looks_like_path = ("/" in candidate or "." in candidate) and " " not in candidate
    return candidate if looks_like_path else None


def matches(path: str, held: str) -> bool:
    if path == held:
        return True
    return bool(GLOB_CHARACTERS & set(held)) and fnmatch.fnmatch(path, held)


def overlaps(files: Iterable[str], held: dict[str, set[str]]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for path in sorted(kept(files)):
        owners = [label for label, paths in held.items() if any(matches(path, other) for other in paths)]
        if owners:
            found[path] = owners
    return found


def format_overlaps(found: dict[str, list[str]]) -> str:
    return "\n".join(f"  {path}: {', '.join(owners)}" for path, owners in found.items())
