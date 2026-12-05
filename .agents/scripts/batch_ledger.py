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
