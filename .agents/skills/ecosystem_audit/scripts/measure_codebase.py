from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ast_metrics import (
    IGNORED_DIRS,
    analyze_python_file,
    compute_hub_and_dead_modules,
    detect_import_cycles,
    discover_python_files,
)

_PINNED_SHA_RE = re.compile(r"@[0-9a-fA-F]{40}(?:\s|$|#)")
_DOCKER_FROM_RE = re.compile(r"^\s*FROM(?:\s+--platform=\S+)?\s+(\S+)(?:\s+AS\s+(\S+))?", re.IGNORECASE)
_USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*['\"]?([^'\"\s#]+)")
_MYPY_TOOL_RE = re.compile(r"\[tool\.mypy\b|(?<![\w.-])mypy(?![\w-])")
_PYRIGHT_TOOL_RE = re.compile(r"\[tool\.(?:based)?pyright\b|(?<![\w.-])(?:based)?pyright(?![\w-])")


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


def audit_module_budgets(repo_root: Path, src_locs: dict[str, int]) -> dict[str, Any]:
    budget_file = find_module_budgets(repo_root)
    if budget_file is None:
        return {
            "present": False,
            "status": "NOT_MEASURED",
            "reason": "no module_budgets.json found in repository",
            "over_budget_count": None,
            "orphaned_override_count": None,
            "stale_override_count": None,
        }

    try:
        raw = json.loads(budget_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {
            "present": True,
            "path": budget_file.relative_to(repo_root).as_posix(),
            "status": "NOT_MEASURED",
            "reason": f"failed to parse budget file: {exc}",
            "over_budget_count": None,
            "orphaned_override_count": None,
            "stale_override_count": None,
        }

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

    over_budget: list[dict[str, Any]] = []
    for relpath, loc in sorted(src_locs.items()):
        if relpath in excludes:
            continue
        limit = overrides.get(relpath, default_max)
        if loc > limit:
            over_budget.append({"path": relpath, "loc": loc, "limit": limit})

    orphaned: list[str] = []
    stale: list[dict[str, Any]] = []
    shrinkable: list[dict[str, Any]] = []
    for relpath, limit in sorted(overrides.items()):
        full = repo_root / relpath
        if not full.exists():
            orphaned.append(relpath)
            continue
        loc = src_locs.get(relpath)
        if loc is None:
            loc = len(full.read_text(encoding="utf-8", errors="replace").splitlines())
        if loc <= default_max:
            stale.append({"path": relpath, "loc": loc, "override": limit, "default": default_max})
        elif limit - loc >= 10:
            shrinkable.append({"path": relpath, "loc": loc, "override": limit})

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


def _scan_dockerfile(path: Path, relpath: str) -> list[dict[str, Any]]:
    unpinned: list[dict[str, Any]] = []
    aliases: set[str] = {"scratch"}
    for line_no, raw_line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = _DOCKER_FROM_RE.match(stripped)
        if not match:
            continue
        image = match.group(1)
        alias = match.group(2)
        if not image.startswith("$") and image.lower() not in aliases and "@sha256:" not in image:
            unpinned.append({"path": relpath, "line": line_no, "image": image})
        if alias:
            aliases.add(alias.lower())
    return unpinned


def audit_tooling_and_supply_chain(repo_root: Path) -> dict[str, Any]:
    typecheckers: set[str] = set()
    pyproject_files = [
        p for p in sorted(repo_root.rglob("pyproject.toml")) if not any(part in IGNORED_DIRS for part in p.parts)
    ]
    for pyproject in pyproject_files:
        text = pyproject.read_text(encoding="utf-8", errors="replace")
        if _MYPY_TOOL_RE.search(text):
            typecheckers.add("mypy")
        if _PYRIGHT_TOOL_RE.search(text):
            typecheckers.add("pyright")

    workflow_dir = repo_root / ".github" / "workflows"
    workflow_files = sorted(workflow_dir.glob("*.y*ml")) if workflow_dir.is_dir() else []
    unpinned_actions: list[dict[str, Any]] = []
    for wf in workflow_files:
        rel = wf.relative_to(repo_root).as_posix()
        text = wf.read_text(encoding="utf-8", errors="replace")
        if _MYPY_TOOL_RE.search(text):
            typecheckers.add("mypy")
        if _PYRIGHT_TOOL_RE.search(text):
            typecheckers.add("pyright")
        for line_no, line in enumerate(text.splitlines(), start=1):
            match = _USES_RE.match(line)
            if not match:
                continue
            ref = match.group(1)
            if ref.startswith("./") or ref.startswith("docker://"):
                continue
            if not _PINNED_SHA_RE.search(ref):
                unpinned_actions.append({"path": rel, "line": line_no, "uses": ref})

    unpinned_docker: list[dict[str, Any]] = []
    for df in sorted(repo_root.rglob("Dockerfile*")):
        if not df.is_file() or any(part in IGNORED_DIRS for part in df.parts):
            continue
        unpinned_docker.extend(_scan_dockerfile(df, df.relative_to(repo_root).as_posix()))

    return {
        "static_typecheckers_configured": sorted(typecheckers),
        "workflow_file_count": len(workflow_files),
        "unpinned_github_actions_count": len(unpinned_actions),
        "unpinned_github_actions": unpinned_actions[:15],
        "unpinned_docker_from_count": len(unpinned_docker),
        "unpinned_docker_from": unpinned_docker[:15],
    }


def _aggregate_files(records: list[dict[str, Any]]) -> dict[str, Any]:
    total_loc = sum(r["loc"] for r in records)
    total_fns = sum(r["functions"] for r in records)
    return_typed = sum(r["return_typed"] for r in records)
    return_typed_pct = round(100.0 * return_typed / total_fns, 1) if total_fns else None
    shallow_wrappers = sum(r["shallow_wrappers"] for r in records)
    wrapper_pct = round(100.0 * shallow_wrappers / total_fns, 1) if total_fns else 0.0
    all_top_fns = sorted(
        (fn for r in records for fn in r["top_functions"]),
        key=lambda item: (-item["cc"], item["path"], item["line"]),
    )
    largest_files = sorted(
        ({"path": r["path"], "loc": r["loc"], "max_cc": r["max_cc"]} for r in records),
        key=lambda item: (-item["loc"], item["path"]),
    )
    doc_mod = sum(r["docstrings_module"] for r in records)
    doc_cls = sum(r["docstrings_class"] for r in records)
    doc_fn = sum(r["docstrings_function"] for r in records)

    return {
        "files": len(records),
        "loc": total_loc,
        "syntax_errors": sum(1 for r in records if r["syntax_error"]),
        "functions": total_fns,
        "return_typed": return_typed,
        "return_typed_pct": return_typed_pct,
        "files_over_200": sum(1 for r in records if r["loc"] > 200),
        "files_over_350": sum(1 for r in records if r["loc"] > 350),
        "files_over_400": sum(1 for r in records if r["loc"] > 400),
        "files_over_900": sum(1 for r in records if r["loc"] > 900),
        "max_cc": all_top_fns[0]["cc"] if all_top_fns else 0,
        "max_nesting": max((r["max_nesting"] for r in records), default=0),
        "top_complexity": all_top_fns[:10],
        "largest_files": largest_files[:10],
        "shallow_wrappers": shallow_wrappers,
        "shallow_wrapper_pct": wrapper_pct,
        "bare_except": sum(r["bare_except"] for r in records),
        "broad_except": sum(r["broad_except"] for r in records),
        "silent_except_pass": sum(r["silent_except_pass"] for r in records),
        "sys_exit_calls": sum(r["sys_exit_calls"] for r in records),
        "direct_env_reads": sum(r["direct_env_reads"] for r in records),
        "docstrings_module": doc_mod,
        "docstrings_class": doc_cls,
        "docstrings_function": doc_fn,
        "docstrings_total": doc_mod + doc_cls + doc_fn,
        "why_comments": sum(r["why_comments"] for r in records),
        "other_prose_comments": sum(r["other_prose_comments"] for r in records),
        "noqa_comments": sum(r["noqa_comments"] for r in records),
        "unittest_imports": sum(r["unittest_imports"] for r in records),
        "test_functions": sum(r["test_functions"] for r in records),
    }


def measure_codebase(worktree: Path) -> dict[str, Any]:
    src_paths, test_paths = discover_python_files(worktree)
    src_records = [analyze_python_file(p, p.relative_to(worktree).as_posix()) for p in src_paths]
    test_records = [analyze_python_file(p, p.relative_to(worktree).as_posix()) for p in test_paths]

    src_imports = {r["module"]: set(r["imports"]) for r in src_records}
    test_imports = {r["module"]: set(r["imports"]) for r in test_records}
    cycles = detect_import_cycles(src_imports)
    hubs, dead_modules = compute_hub_and_dead_modules(src_imports, test_imports)

    src_summary = _aggregate_files(src_records)
    test_summary = _aggregate_files(test_records)
    src_locs = {r["path"]: r["loc"] for r in src_records}
    budgets = audit_module_budgets(worktree, src_locs)
    tooling = audit_tooling_and_supply_chain(worktree)

    return {
        "src": src_summary,
        "tests": {
            "files": test_summary["files"],
            "loc": test_summary["loc"],
            "test_functions": test_summary["test_functions"],
            "files_over_900": test_summary["files_over_900"],
            "largest_files": test_summary["largest_files"][:5],
            "unittest_imports": test_summary["unittest_imports"],
            "docstrings_total": test_summary["docstrings_total"],
            "other_prose_comments": test_summary["other_prose_comments"],
        },
        "architecture": {
            "import_cycle_count": len(cycles),
            "import_cycles": cycles[:15],
            "hub_modules": hubs,
            "unimported_module_count": len(dead_modules),
            "unimported_modules": dead_modules[:15],
        },
        "budgets": budgets,
        "tooling": tooling,
    }
