#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from pathlib import Path

ENGINE_EXIT_CODE = 4
STATUS = "awaiting_independent_check"
FINISHED_STATUSES = frozenset({"completed", STATUS})
WAITS = "waits for the independent check"
NEXT_ACTION = "run the independent acceptance check; do not merge before it has passed"
GATE_LINE = re.compile(r"holon flow terminal gate:[^\n]*finished, waits for the independent check")
SLUG_UNSAFE = re.compile(r"[^a-zA-Z0-9_-]")


def _read_status(path: Path) -> str:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    return str(data.get("status") or "") if isinstance(data, dict) else ""


def engine_waits(exit_code: int, output: str, worktree: Path, slug: str) -> bool:
    if exit_code != ENGINE_EXIT_CODE:
        return False
    clean = SLUG_UNSAFE.sub("-", slug).strip("-") or "default"
    state = worktree / ".holon" / "flow" / f"state-{clean}.json"
    return GATE_LINE.search(output) is not None or _read_status(state) == STATUS


def flow_waits(harness: Path, slug: str) -> bool:
    return _read_status(harness / ".subagent" / f"flow_{slug}_state.json") == STATUS
