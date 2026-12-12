from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from launch_readiness_paths import clean_path, matches
from prototype_patch import FILE_HEADER

RESERVED_PATHS_FILE = Path(__file__).resolve().parents[1] / "reserved_paths.json"
REFUSED = "Refused (reserved path)"


class ReservedPathsInvalid(RuntimeError):
    pass


@dataclass(frozen=True)
class Reservation:
    pattern: str
    beans: tuple[str, ...]


def _reservation(repo: str, entry: object) -> Reservation:
    if not isinstance(entry, dict):
        raise ReservedPathsInvalid(f"{repo}: each entry must be an object with path and beans")
    pattern, beans = entry.get("path"), entry.get("beans")
    if not isinstance(pattern, str) or not pattern.strip():
        raise ReservedPathsInvalid(f"{repo}: an entry has no path")
    if not isinstance(beans, list) or not beans or not all(isinstance(bean, str) and bean.strip() for bean in beans):
        raise ReservedPathsInvalid(f"{repo}: {pattern} names no bean that holds it")
    return Reservation(clean_path(pattern), tuple(beans))


def load_reservations(source: Path | None = None) -> dict[str, list[Reservation]]:
    path = source or RESERVED_PATHS_FILE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ReservedPathsInvalid(f"cannot read {path}: {error}") from error
    if not isinstance(data, dict) or not all(isinstance(entries, list) for entries in data.values()):
        raise ReservedPathsInvalid(f"{path} must map each owner/name repository to a list of entries")
    return {repo.lower(): [_reservation(repo, entry) for entry in entries] for repo, entries in data.items()}


def patch_paths(patch_text: str) -> set[str]:
    found: set[str] = set()
    for line in patch_text.splitlines():
        header = FILE_HEADER.match(line)
        if header:
            found.update((header.group("old"), header.group("new")))
    return found


def reserved_hits(
    repo: str, files: Iterable[str], reservations: Mapping[str, list[Reservation]]
) -> dict[str, Reservation]:
    entries = reservations.get(repo.lower(), [])
    hits: dict[str, Reservation] = {}
    for path in sorted({clean_path(name) for name in files}):
        holder = next((entry for entry in entries if matches(path, entry.pattern)), None)
        if holder is not None:
            hits[path] = holder
    return hits


def reserved_refusals(
    repo: str, scope: Iterable[str], patch_text: str | None = None, source: Path | None = None
) -> list[str]:
    try:
        reservations = load_reservations(source)
    except ReservedPathsInvalid as error:
        return [f"{REFUSED}: the reserved-paths list cannot be read, so the check fails closed: {error}"]
    found = [("intent scope", reserved_hits(repo, scope, reservations))]
    if patch_text:
        found.append(("prototype patch", reserved_hits(repo, patch_paths(patch_text), reservations)))
    return [
        f"{REFUSED}: {path} in the {where} is reserved by the maintainer for bean(s) {', '.join(holder.beans)} "
        f"({holder.pattern} in .agents/reserved_paths.json); leave it out of the scope and the prototype."
        for where, hits in found
        for path, holder in hits.items()
    ]
