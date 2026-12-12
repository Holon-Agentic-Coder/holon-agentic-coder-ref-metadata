from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ast_metrics import IGNORED_DIRS


def find_module_budgets(repo_root: Path) -> Path | None:
    preferred = repo_root / "holon-config" / "hygiene" / "module_budgets.json"
    if preferred.is_file():
        return preferred
    for path in sorted(repo_root.rglob("module_budgets.json")):
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        return path
    return None


def _budget_relpath(repo_root: Path, budget_file: Path, entry_path: str) -> str:
    candidate = (repo_root / entry_path).resolve()
    try:
        return candidate.relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        return entry_path.replace("\\", "/")


def _budget_not_measured(reason: str, extra: dict[str, Any]) -> dict[str, Any]:
    return {
        **extra,
        "status": "NOT_MEASURED",
        "reason": reason,
        "over_budget_count": None,
        "orphaned_override_count": None,
        "stale_override_count": None,
    }


def _over_budget_files(
    src_locs: dict[str, int], excludes: set[str], overrides: dict[str, int], default_max: int
) -> list[dict[str, Any]]:
    over_budget: list[dict[str, Any]] = []
    for relpath, loc in sorted(src_locs.items()):
        if relpath in excludes:
            continue
        limit = overrides.get(relpath, default_max)
        if loc > limit:
            over_budget.append({"path": relpath, "loc": loc, "limit": limit})
    return over_budget


def _override_loc(repo_root: Path, relpath: str, src_locs: dict[str, int]) -> int:
    loc = src_locs.get(relpath)
    if loc is None:
        loc = len((repo_root / relpath).read_text(encoding="utf-8", errors="replace").splitlines())
    return loc


def _classify_overrides(
    repo_root: Path, src_locs: dict[str, int], overrides: dict[str, int], default_max: int
) -> tuple[list[str], list[dict[str, Any]], list[dict[str, Any]]]:
    orphaned: list[str] = []
    stale: list[dict[str, Any]] = []
    shrinkable: list[dict[str, Any]] = []
    for relpath, limit in sorted(overrides.items()):
        if not (repo_root / relpath).exists():
            orphaned.append(relpath)
            continue
        loc = _override_loc(repo_root, relpath, src_locs)
        if loc <= default_max:
            stale.append({"path": relpath, "loc": loc, "override": limit, "default": default_max})
        elif limit - loc >= 10:
            shrinkable.append({"path": relpath, "loc": loc, "override": limit})
    return orphaned, stale, shrinkable


def audit_module_budgets(repo_root: Path, src_locs: dict[str, int]) -> dict[str, Any]:
    budget_file = find_module_budgets(repo_root)
    if budget_file is None:
        return _budget_not_measured("no module_budgets.json found in repository", {"present": False})

    try:
        raw = json.loads(budget_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return _budget_not_measured(
            f"failed to parse budget file: {exc}",
            {"present": True, "path": budget_file.relative_to(repo_root).as_posix()},
        )

    default_max = int(raw.get("default_max_lines", 350))
    excludes = {
        _budget_relpath(repo_root, budget_file, item) for item in raw.get("exclude", []) if isinstance(item, str)
    }
    raw_overrides = raw.get("overrides", {})
    overrides: dict[str, int] = {
        _budget_relpath(repo_root, budget_file, k): int(v)
        for k, v in raw_overrides.items()
        if isinstance(k, str) and isinstance(v, int | float)
    }

    over_budget = _over_budget_files(src_locs, excludes, overrides, default_max)
    orphaned, stale, shrinkable = _classify_overrides(repo_root, src_locs, overrides, default_max)

    return {
        "present": True,
        "path": budget_file.relative_to(repo_root).as_posix(),
        "default_max_lines": default_max,
        "override_count": len(overrides),
        "over_budget_count": len(over_budget),
        "over_budget_files": over_budget,
        "orphaned_override_count": len(orphaned),
        "orphaned_overrides": orphaned,
        "stale_override_count": len(stale),
        "stale_overrides": stale,
        "shrinkable_override_count": len(shrinkable),
    }
