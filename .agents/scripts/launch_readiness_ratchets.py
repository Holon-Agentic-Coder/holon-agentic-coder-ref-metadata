from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from harness_shell import git_stdout
from launch_readiness_paths import kept, matches

WHOLE_TREE_RATCHETS_PATH = "holon-config/hygiene/whole_tree_ratchets.json"


class RatchetConfigInvalid(RuntimeError):
    pass


def ratchet_entries(data: dict, key: str) -> list[str]:
    entries = data.get(key)
    if not isinstance(entries, list) or not all(isinstance(entry, str) and entry.strip() for entry in entries):
        raise RatchetConfigInvalid(f"{WHOLE_TREE_RATCHETS_PATH} field {key!r} must be a list of non-empty strings")
    return entries


def read_whole_tree_ratchets(local: Path | None) -> str | None:
    if local is None:
        return None
    repo_dir = local / "main" if (local / "main").is_dir() else local
    raw = git_stdout(repo_dir, "show", f"origin/main:{WHOLE_TREE_RATCHETS_PATH}")
    if raw is not None:
        return raw
    candidate = repo_dir / WHOLE_TREE_RATCHETS_PATH
    if not candidate.is_file():
        return None
    try:
        return candidate.read_text(encoding="utf-8")
    except OSError as error:
        raise RatchetConfigInvalid(f"failed to read {WHOLE_TREE_RATCHETS_PATH}: {error}") from error


def load_whole_tree_ratchets(local: Path | None) -> tuple[tuple[str, ...], set[str]] | None:
    raw = read_whole_tree_ratchets(local)
    if raw is None:
        return None
    try:
        data = json.loads(raw)
    except ValueError as error:
        raise RatchetConfigInvalid(f"{WHOLE_TREE_RATCHETS_PATH} is not valid JSON: {error}") from error
    if not isinstance(data, dict):
        raise RatchetConfigInvalid(f"{WHOLE_TREE_RATCHETS_PATH} must contain a JSON object")
    raw_roots = ratchet_entries(data, "scan_roots")
    raw_ratchets = ratchet_entries(data, "ratchet_paths")
    scan_roots = tuple(sorted({entry.strip().removeprefix("./").rstrip("/") + "/" for entry in raw_roots}))
    if not scan_roots:
        return None
    return scan_roots, kept(raw_ratchets) | {WHOLE_TREE_RATCHETS_PATH}


def held_ratchet_collisions(files: Iterable[str], held: dict[str, set[str]], local: Path | None) -> list[str]:
    # why: Stage 3 admission reads the config only when another flow is in flight, so a bad one refuses only then
    if not held:
        return []
    return ratchet_collisions(files, held, load_whole_tree_ratchets(local))


def unparseable_ratchets(error: RatchetConfigInvalid) -> str:
    return (
        f"the whole-tree ratchets config cannot be parsed, so Stage 3 admission would refuse this flow while "
        f"another pull request or flow is in flight: {error}"
    )


def _matching_root(path: str, scan_roots: tuple[str, ...]) -> str | None:
    for root in scan_roots:
        if path.startswith(root) or path == root.rstrip("/"):
            return root
    return None


def _is_ratchet_path(path: str, ratchet_paths: set[str]) -> bool:
    return path in ratchet_paths or any(matches(path, rp) for rp in ratchet_paths)


def ratchet_collisions(
    files: Iterable[str],
    held: dict[str, set[str]],
    ratchets: tuple[tuple[str, ...], set[str]] | None,
) -> list[str]:
    if ratchets is None:
        return []
    scan_roots, ratchet_paths = ratchets
    req = kept(files)
    req_roots = sorted({r for p in req if (r := _matching_root(p, scan_roots)) is not None})
    req_ratchets = sorted(p for p in req if _is_ratchet_path(p, ratchet_paths))
    collisions: list[str] = []
    for label, paths in held.items():
        if req_roots:
            held_ratchets = sorted(p for p in paths if _is_ratchet_path(p, ratchet_paths))
            if held_ratchets:
                collisions.append(
                    f"  whole-tree ratchet {'; '.join(held_ratchets)} held by {label} "
                    f"collides with scan root {', '.join(req_roots)}"
                )
        if req_ratchets:
            held_roots = sorted({r for p in paths if (r := _matching_root(p, scan_roots)) is not None})
            if held_roots:
                collisions.append(
                    f"  whole-tree ratchet {'; '.join(req_ratchets)} in intent "
                    f"collides with scan root {', '.join(held_roots)} held by {label}"
                )
    return sorted(set(collisions))
