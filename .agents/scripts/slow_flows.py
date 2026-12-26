from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

HOURS_LIMIT = 4
OVER_LIMIT = "over 4 h since first start"
REGISTER = Path(".agents") / "ledger" / "slow-flows.jsonl"
LIVE_REGISTER = Path(".subagent") / "slow-flows.jsonl"
INSPECTION = re.compile(r"^\W*Flow inspection\b", re.MULTILINE)
CAUSE_AND_ACTION = (re.compile(r"\bcause:", re.IGNORECASE), re.compile(r"\baction:", re.IGNORECASE))
STAMPED_LINE = re.compile(r"^\[(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)\] (.*)")

GhRunner = Callable[[list[str]], str]


def first_start(log_text: str, slug: str) -> datetime | None:
    starts = [int(found) for found in re.findall(rf"\bI-(\d{{10}})-{re.escape(slug)}(?![\w-])", log_text)]
    return datetime.fromtimestamp(min(starts), UTC) if starts else None


def hours_between(start: datetime, end: datetime) -> float:
    return (end - start).total_seconds() / 3600


def flow_events(todo: Path, slug: str) -> list[tuple[datetime, str]]:
    found: dict[tuple[datetime, str], None] = {}
    for log in (todo / f"flow-{slug}.log", todo / f"flow-{slug}.engine.log"):
        if not log.is_file():
            continue
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            if match := STAMPED_LINE.match(line):
                found[(datetime.fromisoformat(match[1]), match[2].strip())] = None
    return sorted(found, key=lambda event: event[0])


def file_rows(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def register_rows(register: Path) -> list[dict[str, Any]]:
    rows = file_rows(register)
    if register.parts[-len(REGISTER.parts) :] != REGISTER.parts:
        return rows
    live = file_rows(register.parents[len(REGISTER.parts) - 1] / LIVE_REGISTER)
    return rows + [row for row in live if row not in rows]


def latest_inspection(comments: Iterable[dict[str, str]], since: datetime) -> datetime | None:
    written = (
        datetime.fromisoformat(comment["createdAt"])
        for comment in comments
        if INSPECTION.search(comment.get("body") or "")
        and all(part.search(comment["body"]) for part in CAUSE_AND_ACTION)
    )
    return max((moment for moment in written if moment >= since), default=None)


def card_comments(gh: GhRunner, ref: str) -> list[dict[str, str]]:
    repository, number = ref.split("#")
    full = repository if "/" in repository else f"Holon-Agentic-Coder/{repository}"
    return json.loads(gh(["issue", "view", number, "--repo", full, "--json", "comments"]))["comments"]


def _inspection_covers(inspected: datetime | None, entries: list[dict[str, Any]], over: bool, now: datetime) -> bool:
    if inspected is None or any(datetime.fromisoformat(row["at"]) > inspected for row in entries):
        return False
    return not over or hours_between(inspected, now) < HOURS_LIMIT


def _entries(register: Path, slug: str, since: datetime) -> list[dict[str, Any]]:
    return [
        row for row in register_rows(register) if row["flow"] == slug and datetime.fromisoformat(row["at"]) >= since
    ]


def slow_note(gh: GhRunner, slug: str, log_path: str, cards: Iterable[str], now: datetime, register: Path) -> str:
    if not slug or not log_path or not Path(log_path).is_file():
        return ""
    started = first_start(Path(log_path).read_text(encoding="utf-8", errors="replace"), slug)
    if started is None:
        return ""
    entries = _entries(register, slug, started)
    hours = hours_between(started, now)
    over = hours >= HOURS_LIMIT
    if not entries and not over:
        return ""
    comments = [comment for ref in cards for comment in card_comments(gh, ref)]
    if _inspection_covers(latest_inspection(comments, started), entries, over, now):
        return ""
    signs = dict.fromkeys(sign for row in entries for sign in row["signs"] if sign != OVER_LIMIT)
    mark = "over the limit, no decision recorded" if over else "slow flow, no recorded cause"
    return f"{mark} ({'; '.join([*signs, f'{hours:.1f} h since first start'])})"
