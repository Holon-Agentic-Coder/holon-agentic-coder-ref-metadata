from __future__ import annotations

from datetime import datetime
from pathlib import Path

import flow_stops
import slow_flows
from flow_progress_models import CLOSED_STAGE, MERGED_STAGE, REPO_NAME_BY_GITHUB, InFlightRow
from flow_progress_time import time_note

GITHUB_BY_REPO_NAME = {name: github for github, name in REPO_NAME_BY_GITHUB.items()}


def _slow(gh: slow_flows.GhRunner, row: InFlightRow, todo: Path, now: datetime) -> str:
    github = GITHUB_BY_REPO_NAME.get(row.target)
    cards = [f"{github}#{number}" for number in row.issue_nums] if github else []
    log = str(todo / f"flow-{row.slug}.log")
    try:
        return slow_flows.slow_note(gh, row.slug, log, cards, now, todo.parent / slow_flows.REGISTER)
    except RuntimeError as failure:
        return f"slow flow check failed, card not read: {failure}"


def _stopped(gh: slow_flows.GhRunner, root: Path) -> dict[str, str]:
    try:
        stops = flow_stops.undiagnosed(root, gh)
    except RuntimeError as failure:
        return {"": f"flow stops could not be checked: {failure}"}
    return {stop.slug: "stopped, not diagnosed" for stop in stops}


def mark_limits(rows: list[InFlightRow], gh: slow_flows.GhRunner, todo: Path, now: datetime) -> None:
    slow_rows = []
    stopped = _stopped(gh, todo.parent)
    for row in rows:
        if row.stage in (MERGED_STAGE, CLOSED_STAGE) or row.mergeable_now or not row.slug:
            continue
        mark = "; ".join(part for part in (stopped.get(row.slug) or stopped.get(""), _slow(gh, row, todo, now)) if part)
        found = (mark, "" if row.notes == "—" else row.notes, time_note(todo, row.slug, now, row.live))
        if any(found):
            row.notes = "; ".join(part for part in found if part)
        if mark:
            slow_rows.append(row)
    rows.sort(key=lambda row: row not in slow_rows)
