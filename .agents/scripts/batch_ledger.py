#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path
from typing import Any

import stamp

ROOT = Path(__file__).resolve().parents[2]
RELATIVE_LEDGER = Path(".agents") / "ledger" / "batch-readiness.jsonl"
LEDGER = ROOT / RELATIVE_LEDGER
READY, NOT_READY, SUPERSEDED, ENVIRONMENT = "ready", "not-ready", "superseded", "environment"
NOT_RUN = "not-run"
_GREEN_SUBSET_RE = re.compile(r"combined check green for ((?:#\d+\s*)+)")


def ledger_path(repo_root: Path) -> Path:
    return repo_root / RELATIVE_LEDGER


def batch_row(
    repo: str,
    heads: Sequence[tuple[int, str]],
    base_sha: str | None,
    ready: bool,
    summary: str,
    flaky: Sequence[str] = (),
    *,
    verdict: str | None = None,
    started_at: str | None = None,
    ended_at: str | None = None,
    failed_tests: Sequence[str] = (),
    first_error: str = "",
    environment: str | None = None,
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "recorded_at": stamp.current_stamp(),
        "repo": repo,
        "prs": [{"number": number, "head_sha": head} for number, head in heads],
        "base_sha": base_sha,
        "verdict": verdict or (READY if ready else NOT_READY),
        "summary": summary.splitlines()[0],
    }
    if started_at:
        row["started_at"] = started_at
    if ended_at:
        row["ended_at"] = ended_at
    if flaky:
        row["flaky"] = list(flaky)
    if failed_tests:
        row["failed_tests"] = list(failed_tests)
    if first_error:
        row["first_error"] = first_error
    if environment:
        row["environment"] = environment
    return row


def append(row: Mapping[str, Any], ledger: Path = LEDGER) -> None:
    existing = ledger.read_text(encoding="utf-8") if ledger.exists() else ""
    separator = "" if existing.endswith("\n") or not existing else "\n"
    with ledger.open("a", encoding="utf-8") as handle:
        handle.write(separator + json.dumps(row, ensure_ascii=False) + "\n")


def rows(ledger: Path) -> list[dict[str, Any]]:
    if not ledger.exists():
        return []
    return [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]


def _row_green_numbers(row: Mapping[str, Any]) -> set[int] | None:
    verdict = row.get("verdict")
    if verdict == READY:
        return None
    if verdict != NOT_READY:
        return set()
    match = _GREEN_SUBSET_RE.search(str(row.get("summary") or ""))
    if not match:
        return set()
    return {int(number) for number in re.findall(r"#(\d+)", match.group(1))}


def covered_prs(row: Mapping[str, Any], repo: str, heads: Mapping[int, str]) -> set[int]:
    if row.get("repo") != repo:
        return set()
    green = _row_green_numbers(row)
    if green is not None and not green:
        return set()
    recorded = _row_heads(row)
    return {
        number
        for number, head in heads.items()
        if number in recorded and (green is None or number in green) and (not head or recorded[number] == head)
    }


def covers(row: Mapping[str, Any], repo: str, heads: Mapping[int, str]) -> bool:
    if row.get("repo") != repo:
        return False
    green = _row_green_numbers(row)
    if green is not None and not green:
        return False
    return len(covered_prs(row, repo, heads)) == len(heads)


def uncovered_prs(ledger: Path, repo: str, heads: Mapping[int, str]) -> list[int]:
    best: set[int] = set()
    for row in rows(ledger):
        covered = covered_prs(row, repo, heads)
        if len(covered) == len(heads):
            return []
        if len(covered) >= len(best):
            best = covered
    return [number for number in heads if number not in best]


def sweep_recorded(ledger: Path, repo: str, heads: Mapping[int, str]) -> bool:
    return any(covers(row, repo, heads) for row in rows(ledger))


def _row_heads(row: Mapping[str, Any]) -> dict[int, str]:
    return {int(pr["number"]): str(pr["head_sha"]) for pr in row.get("prs", ()) if "number" in pr and "head_sha" in pr}


def _numbers_on_rows(
    on_base: Sequence[Mapping[str, Any]], heads: Mapping[int, str], verdict: str, *, same_head: bool
) -> set[int]:
    return {
        n
        for row in on_base
        if row.get("verdict") == verdict
        for n, sha in _row_heads(row).items()
        if n in heads and (sha == heads[n]) == same_head
    }


def _ready_matches(
    on_base: Sequence[Mapping[str, Any]], idx: int, heads: Mapping[int, str], requested: list[int]
) -> list[int]:
    recorded = _row_heads(on_base[idx])
    newer_not_ready = _numbers_on_rows(on_base[idx + 1 :], heads, NOT_READY, same_head=True)
    return [n for n in requested if recorded.get(n) == heads[n] and n not in newer_not_ready]


def _best_ready(on_base: Sequence[Mapping[str, Any]], heads: Mapping[int, str], requested: list[int]) -> list[int]:
    best_ready: list[int] = []
    for idx in range(len(on_base) - 1, -1, -1):
        if on_base[idx].get("verdict") != READY:
            continue
        matched = _ready_matches(on_base, idx, heads, requested)
        if len(matched) == len(requested):
            return matched
        if len(matched) > len(best_ready):
            best_ready = matched
    return best_ready


def _held_reason(number: int, not_ready_numbers: set[int], not_run_numbers: set[int], stale: set[int]) -> str:
    if number in not_ready_numbers:
        return "flagged not-ready on current origin/main"
    if number in not_run_numbers:
        return "combined tests not run; CI on the pull request decides"
    if number in stale:
        return "PR head moved since recorded BATCH READY row"
    return "no covering BATCH READY row on current origin/main"


def resolve_verdict(
    reports: Sequence[Any], batch_ready: bool, line: str, result: Any, post_superseded: str | None
) -> tuple[bool, str, str | None]:
    if post_superseded or (result is not None and result.superseded):
        return False, post_superseded or line, SUPERSEDED
    if result is not None and result.environment_cause:
        return False, line, ENVIRONMENT
    if result is not None and result.tests_not_run and all(report.ready for report in reports):
        return False, line, NOT_RUN
    return batch_ready, line, None


def _decided_by_own_ci(requested: list[int], own_ci_ready: Collection[int], not_run_numbers: set[int]) -> list[int]:
    if len(requested) != 1 or requested[0] not in not_run_numbers or requested[0] not in own_ci_ready:
        return []
    return list(requested)


def verify_sweep(
    ledger: Path,
    repo: str,
    base_sha: str,
    heads: Mapping[int, str],
    own_ci_ready: Collection[int] = (),
) -> dict[str, Any]:
    requested = [int(number) for number in heads]
    if not base_sha:
        return {
            "ok": False,
            "repo": repo,
            "base_sha": base_sha,
            "ready_prs": [],
            "held": [{"number": number, "reason": "origin/main SHA could not be read"} for number in requested],
        }
    on_base = [row for row in rows(ledger) if row.get("repo") == repo and row.get("base_sha") == base_sha]
    best_ready = _best_ready(on_base, heads, requested)
    not_ready_numbers = _numbers_on_rows(on_base, heads, NOT_READY, same_head=True)
    stale_head_numbers = _numbers_on_rows(on_base, heads, READY, same_head=False)
    not_run_numbers = _numbers_on_rows(on_base, heads, NOT_RUN, same_head=True)
    own_ci = [] if best_ready else _decided_by_own_ci(requested, own_ci_ready, not_run_numbers - not_ready_numbers)
    best_ready = best_ready or own_ci
    ready_set = set(best_ready)
    held = [
        {"number": number, "reason": _held_reason(number, not_ready_numbers, not_run_numbers, stale_head_numbers)}
        for number in requested
        if number not in ready_set
    ]

    return {
        "ok": len(held) == 0 and len(best_ready) == len(requested) and len(requested) > 0,
        "repo": repo,
        "base_sha": base_sha,
        "ready_prs": best_ready,
        "held": held,
        "own_ci": bool(own_ci),
    }
