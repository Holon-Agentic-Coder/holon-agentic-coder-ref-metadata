#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import stamp  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RELATIVE_LEDGER = Path(".agents") / "ledger" / "batch-readiness.jsonl"
LEDGER = ROOT / RELATIVE_LEDGER
READY, NOT_READY = "ready", "not-ready"


def ledger_path(repo_root: Path) -> Path:
    return repo_root / RELATIVE_LEDGER


def batch_row(
    repo: str,
    heads: Sequence[tuple[int, str]],
    base_sha: str | None,
    ready: bool,
    summary: str,
    flaky: Sequence[str] = (),
) -> dict[str, Any]:
    row = {
        "recorded_at": stamp.current_stamp(),
        "repo": repo,
        "prs": [{"number": number, "head_sha": head} for number, head in heads],
        "base_sha": base_sha,
        "verdict": READY if ready else NOT_READY,
        "summary": summary.splitlines()[0],
    }
    return {**row, "flaky": list(flaky)} if flaky else row


def append(row: Mapping[str, Any], ledger: Path = LEDGER) -> None:
    existing = ledger.read_text(encoding="utf-8") if ledger.exists() else ""
    separator = "" if existing.endswith("\n") or not existing else "\n"
    with ledger.open("a", encoding="utf-8") as handle:
        handle.write(separator + json.dumps(row, ensure_ascii=False) + "\n")


def rows(ledger: Path) -> list[dict[str, Any]]:
    if not ledger.exists():
        return []
    return [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]


def covers(row: Mapping[str, Any], repo: str, heads: Mapping[int, str]) -> bool:
    if row.get("repo") != repo or row.get("verdict") != READY:
        return False
    recorded = {pr["number"]: pr["head_sha"] for pr in row.get("prs", [])}
    return all(number in recorded and (not head or recorded[number] == head) for number, head in heads.items())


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


def _held_reason(number: int, not_ready_numbers: set[int], stale_head_numbers: set[int]) -> str:
    if number in not_ready_numbers:
        return "flagged not-ready on current origin/main"
    if number in stale_head_numbers:
        return "PR head moved since recorded BATCH READY row"
    return "no covering BATCH READY row on current origin/main"


def verify_sweep(
    ledger: Path,
    repo: str,
    base_sha: str,
    heads: Mapping[int, str],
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
    ready_set = set(best_ready)
    not_ready_numbers = _numbers_on_rows(on_base, heads, NOT_READY, same_head=True)
    stale_head_numbers = _numbers_on_rows(on_base, heads, READY, same_head=False)
    held = [
        {"number": number, "reason": _held_reason(number, not_ready_numbers, stale_head_numbers)}
        for number in requested
        if number not in ready_set
    ]

    return {
        "ok": len(held) == 0 and len(best_ready) == len(requested) and len(requested) > 0,
        "repo": repo,
        "base_sha": base_sha,
        "ready_prs": best_ready,
        "held": held,
    }
