from __future__ import annotations

import hashlib
import json
import os
import sys
from collections.abc import Iterator
from pathlib import Path

from wait_for import redact

DEFAULT_MAX_BYTES = 5 * 1024 * 1024
DEFAULT_KEEP = 5
FAILED_CONCLUSIONS = frozenset({"failure", "cancelled", "timed_out", "action_required", "startup_failure", "stale"})


def rotated_paths_oldest_first(log_path: Path, keep: int) -> list[Path]:
    return [log_path.with_name(f"{log_path.name}.{i}") for i in range(keep, 0, -1)] + [log_path]


def rotate_if_needed(log_path: Path, max_bytes: int, keep: int) -> None:
    if not log_path.exists() or log_path.stat().st_size < max_bytes:
        return
    oldest = log_path.with_name(f"{log_path.name}.{keep}")
    if oldest.exists():
        oldest.unlink()
    for i in range(keep - 1, 0, -1):
        src = log_path.with_name(f"{log_path.name}.{i}")
        if src.exists():
            src.rename(log_path.with_name(f"{log_path.name}.{i + 1}"))
    log_path.rename(log_path.with_name(f"{log_path.name}.1"))


def read_events(log_path: Path, keep: int = DEFAULT_KEEP) -> Iterator[dict]:
    for path in rotated_paths_oldest_first(log_path, keep):
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    continue  # why: a torn final line from a killed writer is skipped, not fatal


def load_json(path: Path, default: dict) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except json.JSONDecodeError:
        print(redact(f"warning: {path} is not valid JSON; starting from an empty state"), file=sys.stderr)
        return default


def write_json_atomic(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.partial")
    tmp.write_text(redact(json.dumps(data, indent=2, sort_keys=True)) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def event_id(event_type: str, repo: str, pr: int, sha: str | None, key: str) -> str:
    raw = f"{event_type}|{repo}|{pr}|{sha}|{key}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def check_runs_path(repo: str, sha: str | None) -> str:
    return f"repos/{repo}/commits/{sha}/check-runs?per_page=100"


def summarise_check_runs(body: object) -> tuple[str, list[str]]:
    runs = body.get("check_runs", []) if isinstance(body, dict) else []
    if not runs:
        return "ci_pending", []
    failing = sorted(r.get("name", "?") for r in runs if (r.get("conclusion") or "") in FAILED_CONCLUSIONS)
    if failing:
        return "ci_failed", failing
    if any(r.get("status") != "completed" for r in runs):
        return "ci_pending", []
    return "ci_passed", []
