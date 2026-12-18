from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ast_metrics import (
    analyze_python_file,
    compute_hub_and_dead_modules,
    detect_import_cycles,
    discover_python_files,
)
from measure_codebase_budgets import audit_module_budgets
from measure_codebase_budgets import find_module_budgets as find_module_budgets
from measure_codebase_supply_chain import audit_tooling_and_supply_chain

SHALLOW_WRAPPER_RATCHET_SCRIPT = "scripts/check_shallow_wrappers.py"

SHALLOW_WRAPPER_RATCHET_TIMEOUT_SECONDS = 120

RatchetRunner = Callable[[Path], "subprocess.CompletedProcess[str]"]


def run_shallow_wrapper_ratchet(worktree: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, SHALLOW_WRAPPER_RATCHET_SCRIPT, "--json"],
        cwd=str(worktree),
        capture_output=True,
        text=True,
        check=False,
        timeout=SHALLOW_WRAPPER_RATCHET_TIMEOUT_SECONDS,
    )


def _ratchet_not_measured(reason: str) -> dict[str, Any]:
    return {
        "status": "NOT_MEASURED",
        "reason": reason,
        "script": SHALLOW_WRAPPER_RATCHET_SCRIPT,
        "wrapper_count": None,
        "total_functions": None,
        "wrapper_ratio": None,
    }


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def measure_target_shallow_wrapper_ratchet(
    worktree: Path, runner: RatchetRunner = run_shallow_wrapper_ratchet
) -> dict[str, Any]:
    if not (worktree / SHALLOW_WRAPPER_RATCHET_SCRIPT).is_file():
        return _ratchet_not_measured(f"{SHALLOW_WRAPPER_RATCHET_SCRIPT} not present in repository")
    try:
        completed = runner(worktree)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return _ratchet_not_measured(f"{SHALLOW_WRAPPER_RATCHET_SCRIPT} --json did not run: {exc}")
    try:
        payload = json.loads(completed.stdout)
    except ValueError:
        payload = None
    if not isinstance(payload, dict):
        detail = (completed.stderr or completed.stdout).strip().splitlines()
        return _ratchet_not_measured(
            f"{SHALLOW_WRAPPER_RATCHET_SCRIPT} --json exited {completed.returncode} without a JSON report"
            + (f": {detail[-1][:200]}" if detail else "")
        )
    wrapper_count = payload.get("wrapper_count")
    total_functions = payload.get("total_functions")
    if not _is_count(wrapper_count) or not _is_count(total_functions):
        return _ratchet_not_measured(
            f"{SHALLOW_WRAPPER_RATCHET_SCRIPT} --json report lacks integer wrapper_count and total_functions"
        )
    return {
        "status": "MEASURED",
        "script": SHALLOW_WRAPPER_RATCHET_SCRIPT,
        "wrapper_count": wrapper_count,
        "total_functions": total_functions,
        "wrapper_ratio": round(wrapper_count / total_functions, 6) if total_functions else 0.0,
        "ratchet_passed": payload.get("passed") if isinstance(payload.get("passed"), bool) else None,
    }


def _total(records: list[dict[str, Any]], key: str) -> int:
    return sum(r[key] for r in records)


def _count_files_over(records: list[dict[str, Any]], max_loc: int) -> int:
    return sum(1 for r in records if r["loc"] > max_loc)


def _percent_or(part: int, whole: int, fallback: float | None) -> float | None:
    return round(100.0 * part / whole, 1) if whole else fallback


def _ranked_functions(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        (fn for r in records for fn in r["top_functions"]),
        key=lambda item: (-item["cc"], item["path"], item["line"]),
    )


def _shallow_wrapper_list(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        (item for r in records for item in r["shallow_wrapper_items"]),
        key=lambda item: (item["path"], item["line"], item["name"]),
    )


def _largest_files(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        ({"path": r["path"], "loc": r["loc"], "max_cc": r["max_cc"]} for r in records),
        key=lambda item: (-item["loc"], item["path"]),
    )


def _aggregate_files(records: list[dict[str, Any]]) -> dict[str, Any]:
    total_fns = _total(records, "functions")
    return_typed = _total(records, "return_typed")
    shallow_wrappers = _total(records, "shallow_wrappers")
    all_top_fns = _ranked_functions(records)
    doc_mod = _total(records, "docstrings_module")
    doc_cls = _total(records, "docstrings_class")
    doc_fn = _total(records, "docstrings_function")

    return {
        "files": len(records),
        "loc": _total(records, "loc"),
        "syntax_errors": sum(1 for r in records if r["syntax_error"]),
        "functions": total_fns,
        "return_typed": return_typed,
        "return_typed_pct": _percent_or(return_typed, total_fns, None),
        "files_over_200": _count_files_over(records, 200),
        "files_over_350": _count_files_over(records, 350),
        "files_over_400": _count_files_over(records, 400),
        "files_over_900": _count_files_over(records, 900),
        "max_cc": all_top_fns[0]["cc"] if all_top_fns else 0,
        "max_nesting": max((r["max_nesting"] for r in records), default=0),
        "top_complexity": all_top_fns[:10],
        "largest_files": _largest_files(records)[:10],
        "shallow_wrappers": shallow_wrappers,
        "shallow_wrapper_pct": _percent_or(shallow_wrappers, total_fns, 0.0),
        "shallow_wrapper_list": _shallow_wrapper_list(records),
        "bare_except": _total(records, "bare_except"),
        "broad_except": _total(records, "broad_except"),
        "silent_except_pass": _total(records, "silent_except_pass"),
        "unlogged_broad_except": _total(records, "unlogged_broad_except"),
        "sys_exit_calls": _total(records, "sys_exit_calls"),
        "direct_env_reads": _total(records, "direct_env_reads"),
        "docstrings_module": doc_mod,
        "docstrings_class": doc_cls,
        "docstrings_function": doc_fn,
        "docstrings_total": doc_mod + doc_cls + doc_fn,
        "why_comments": _total(records, "why_comments"),
        "other_prose_comments": _total(records, "other_prose_comments"),
        "noqa_comments": _total(records, "noqa_comments"),
        "unittest_imports": _total(records, "unittest_imports"),
        "test_functions": _total(records, "test_functions"),
    }


def measure_codebase(worktree: Path, ratchet_runner: RatchetRunner = run_shallow_wrapper_ratchet) -> dict[str, Any]:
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
        "target_shallow_wrapper_ratchet": measure_target_shallow_wrapper_ratchet(worktree, ratchet_runner),
    }
