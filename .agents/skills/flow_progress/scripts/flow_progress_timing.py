from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from flow_progress_models import BRANCH_SLUG_RE, BRANCH_TS_RE


def parse_iso(text: Any) -> datetime | None:
    if not isinstance(text, str) or not text:
        return None
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def branch_started(branch: str | None) -> datetime | None:
    m = BRANCH_TS_RE.match(branch or "")
    if not m:
        return None
    try:
        return datetime.fromtimestamp(int(m.group(1)), tz=UTC)
    except (ValueError, OverflowError, OSError):
        return None


def root_slug_of(*branches: str | None) -> str | None:
    for branch in branches:
        m = BRANCH_SLUG_RE.match(branch or "")
        if m:
            return m.group(1)
    return None


def derive_stage_started(
    current_stage: str | None, stage_results: dict[str, Any], timestamp: str | None, mtime: datetime | None
) -> datetime | None:
    cur = stage_results.get(current_stage) if current_stage else None
    if isinstance(cur, dict):
        started = parse_iso(cur.get("start_time"))
        if started:
            return started
    ends = [parse_iso(v.get("end_time")) for v in stage_results.values() if isinstance(v, dict)]
    ends_ok = [t for t in ends if t]
    if ends_ok:
        return max(ends_ok)
    return parse_iso(timestamp) or mtime


def ledger_first_created(ledger: Path, root_slug: str | None) -> datetime | None:
    if not root_slug or not ledger.is_file():
        return None
    pattern = re.compile(rf"^I-\d+-{re.escape(root_slug)}/")
    earliest: datetime | None = None
    try:
        lines = ledger.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict) or not pattern.match(str(row.get("branch") or "")):
            continue
        created = parse_iso(row.get("created_at"))
        if created and (earliest is None or created < earliest):
            earliest = created
    return earliest


def earliest_of(*candidates: datetime | None) -> datetime | None:
    present = [c for c in candidates if c]
    return min(present) if present else None


def format_duration(start: datetime | None, now: datetime) -> str:
    if start is None:
        return "—"
    secs = max(0, int((now - start).total_seconds()))
    if secs < 60:
        return f"{secs}s"
    if secs < 3600:
        return f"{secs // 60}m"
    if secs < 86400:
        return f"{secs // 3600}h{(secs % 3600) // 60:02d}m"
    return f"{secs // 86400}d{(secs % 86400) // 3600}h"


def format_etime(etime: str) -> str:
    days = 0
    rest = etime.strip()
    if "-" in rest:
        d_str, rest = rest.split("-", 1)
        try:
            days = int(d_str)
        except ValueError:
            days = 0
    parts = rest.split(":")
    try:
        nums = [int(p) for p in parts]
    except ValueError:
        return etime
    if len(nums) == 3:
        hours, mins, secs = nums
    elif len(nums) == 2:
        hours, mins, secs = 0, nums[0], nums[1]
    else:
        return etime

    total_hours = days * 24 + hours
    if total_hours > 0:
        return f"{total_hours}h{mins:02d}m"
    if mins > 0:
        return f"{mins}m"
    return f"{secs}s"


def _truncate(text: str, limit: int = 64) -> str:
    collapsed = " ".join(text.split())
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 1].rstrip() + "…"


def _escape_cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def truncate_slug(slug: str, limit: int = 32) -> str:
    if len(slug) <= limit:
        return slug
    head = slug[: limit + 1]
    cut = head[:limit] if "-" not in head[1:] else head[: head.rindex("-")]
    return cut[:limit].rstrip("-") or slug[:limit]


def slug_aliases(slug: str, limit: int = 32) -> list[str]:
    if not slug:
        return []
    return list(dict.fromkeys(alias for alias in (slug, truncate_slug(slug, limit), slug[:limit].rstrip("-")) if alias))
